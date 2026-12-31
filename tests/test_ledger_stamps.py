"""A3: public timestamps for the ledger, and the rule-based forecasts."""
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import ledger as L  # noqa: E402
import ledger_stamps as S  # noqa: E402

ots = pytest.importorskip("opentimestamps")
from opentimestamps.core.notary import BitcoinBlockHeaderAttestation, PendingAttestation  # noqa: E402
from opentimestamps.core.op import OpSHA256  # noqa: E402
from opentimestamps.core.serialize import StreamSerializationContext  # noqa: E402
from opentimestamps.core.timestamp import DetachedTimestampFile, Timestamp  # noqa: E402


def _chain(tmp_path, monkeypatch, n=3):
    f = tmp_path / "p.jsonl"
    monkeypatch.setattr(L.read, "__defaults__", (f,))
    monkeypatch.setattr(L.append, "__defaults__", (f,))
    monkeypatch.setattr(S, "STAMPS", tmp_path / "stamps")
    for i in range(n):
        L.append({"type": "prediction", "id": f"x{i}"})
    return L.read()


def _proof(txt: Path, attestation):
    digest = hashlib.sha256(txt.read_bytes()).digest()
    ts = Timestamp(digest)
    ts.attestations.add(attestation)
    buf = io.BytesIO()
    DetachedTimestampFile(OpSHA256(), ts).serialize(StreamSerializationContext(buf))
    txt.with_name(txt.name + ".ots").write_bytes(buf.getvalue())
    return digest


def test_stamp_file_names_the_chain_head(tmp_path, monkeypatch):
    rows = _chain(tmp_path, monkeypatch)
    f = S.stamp_file(rows)
    assert json.loads(f.read_text()) == {"ledger": "research/ledger/predictions.jsonl", "lines": 3, "head": rows[-1]["hash"]}
    assert S.stamp_file(rows) is None  # already stamped


def test_confirmed_pending_and_forged(tmp_path, monkeypatch):
    rows = _chain(tmp_path, monkeypatch)
    txt = S.stamp_file(rows)
    digest = _proof(txt, BitcoinBlockHeaderAttestation(800000))
    good = lambda h, e: digest[::-1].hex()  # noqa: E731  the explorer's merkle root for that block
    assert S.verify_one(txt, rows, merkle_root=good)["status"] == "confirmed"
    assert S.verify_one(txt, rows, merkle_root=lambda h, e: "00" * 32)["status"] == "bad"
    _proof(txt, PendingAttestation("https://alice.btc.calendar.opentimestamps.org"))
    assert S.verify_one(txt, rows, merkle_root=good)["status"] == "pending"
    # rewriting history: a rebuilt chain no longer has the stamped hash at that line
    rebuilt = [dict(r, hash="f" * 64) for r in rows]
    assert S.verify_one(txt, rebuilt, merkle_root=good)["status"] == "bad"


def _px(start="2018-01-01", end="2026-12-30"):
    days = pd.bdate_range(start, end)
    return pd.Series(np.exp(np.linspace(0, 1, len(days))), index=days)


def test_halloween_and_vix_outcomes():
    px = _px()
    o = L.outcome({"kind": "halloween", "season": 2026}, px)
    assert o["entry"] == "2025-10-31" and o["exit"] == "2026-10-30" and "hit" in o
    assert L.outcome({"kind": "halloween", "season": 2027}, px) is None  # Oct 2027 hasn't happened
    vix = pd.Series(np.linspace(20, 10, len(px)), index=px.index)
    assert L.outcome({"kind": "vix_crush", "date": "2026-02-02"}, px, vix)["hit"] == 1
    assert L.outcome({"kind": "vix_crush", "date": "2026-02-02"}, px) is None  # no VIX, no grade


def test_valuation_forecast_never_enters_at_a_known_close(monkeypatch):
    months = pd.period_range("1999-01", "2026-11", freq="M")
    v = pd.DataFrame({"pb": np.linspace(2, 4, len(months)), "level": np.linspace(1000, 26000, len(months))},
                     index=months.to_timestamp(how="end").normalize())
    monkeypatch.setattr(L.lab, "monthly_valuation", lambda: v)
    monkeypatch.setattr(L.lab, "close", lambda *a, **k: _px())
    px = _px()
    mid = [c for c in L.rule_forecasts(pd.Timestamp("2026-12-15"), pd.Timestamp("2027-01-29"), px) if c["spec"]["kind"] == "valuation_3y"]
    assert mid and mid[0]["opens"] == "2026-12-31" and mid[0]["spec"]["month"] == "2026-12"
    last_day = L.rule_forecasts(pd.Timestamp("2026-12-31 20:00"), pd.Timestamp("2027-02-14"), px)
    assert not [c for c in last_day if c["spec"]["kind"] == "valuation_3y"]
