"""The provenance ledger and the scheduled grading of the forward ledger."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from cycles import provenance as P

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import ledger as L  # noqa: E402

CSV = b"date,close\n2026-12-01,100.0\n2026-12-02,101.5\n"


def test_record_only_new_versions(tmp_path):
    led, f = tmp_path / "downloads.jsonl", tmp_path / "x.csv"
    f.write_bytes(CSV)
    row = P.record(f, "https://example.org/x?period1=1&period2=1767000000&interval=1d", file=led)
    assert row["body"]["sha256"] == P.sha256(CSV)
    assert row["body"]["last_date"] == "2026-12-02"
    assert "period2" not in row["body"]["url"] and row["body"]["url"].endswith("interval=1d")
    assert P.record(f, "https://example.org/x", file=led) is None  # same bytes: nothing added
    f.write_bytes(CSV + b"2026-12-03,99.0\n")
    assert P.record(f, "https://example.org/x", file=led)["body"]["last_date"] == "2026-12-03"
    assert P.verify(led) == (True, 2)
    assert P.USED["x.csv"] == P.sha256(f.read_bytes())


def test_editing_a_recorded_hash_breaks_the_chain(tmp_path):
    led, f = tmp_path / "downloads.jsonl", tmp_path / "x.csv"
    for i in range(3):
        f.write_bytes(CSV + str(i).encode())
        P.record(f, "u", file=led)
    lines = led.read_text().splitlines()
    lines[1] = lines[1].replace(P.sha256(CSV + b"1"), "0" * 64)
    led.write_text("\n".join(lines) + "\n")
    assert P.verify(led) == (False, 1)


def test_append_only_check():
    old = "a\nb\n"
    assert P.extends(old, old + "c\n")
    assert P.extends("", "a\n")
    assert not P.extends(old, "a\nB\nc\n")  # an old line changed
    assert not P.extends(old, "a\n")  # a line dropped


def test_recording_can_be_switched_off(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "ENABLED", False)
    f = tmp_path / "x.csv"
    f.write_bytes(CSV)
    assert P.record(f, "u", file=tmp_path / "d.jsonl") is None and not (tmp_path / "d.jsonl").exists()


def test_committed_provenance_is_intact():
    assert P.verify()[0]


def _chain_with_matured_prediction(tmp_path, monkeypatch):
    f = tmp_path / "p.jsonl"
    monkeypatch.setattr(L.read, "__defaults__", (f,))
    monkeypatch.setattr(L.append, "__defaults__", (f,))
    L.append({"type": "genesis"})
    L.append({"type": "prediction", "id": "tom:2026-10", "prob": 0.6, "base": 0.55, "claim": "test",
              "spec": {"kind": "turn_of_month", "month": "2026-10"}})
    L.append({"type": "prediction", "id": "tom:2026-12", "prob": 0.6, "base": 0.55, "claim": "not yet",
              "spec": {"kind": "turn_of_month", "month": "2026-12"}})
    days = pd.bdate_range("2026-09-01", "2026-12-30")
    px = pd.Series(np.linspace(100, 110, len(days)), index=days)
    monkeypatch.setattr(L.lab, "nifty", lambda: px)
    monkeypatch.setitem(P.USED, "ohlcv_nsei.csv", "ab" * 32)
    return f


def test_grading_appends_results_with_the_price_hash(tmp_path, monkeypatch):
    f = _chain_with_matured_prediction(tmp_path, monkeypatch)
    before = f.read_text()
    L.resolve()
    rows = L.read()
    assert P.extends(before, f.read_text()) and L.verify(f) == (True, 4)
    res = rows[-1]["body"]
    assert res["type"] == "result" and res["id"] == "tom:2026-10" and res["hit"] == 1
    assert res["prices"] == {"file": "ohlcv_nsei.csv", "sha256": "ab" * 32, "last_date": "2026-12-30"}
    L.resolve()  # grading twice adds nothing
    assert len(L.read()) == 4
