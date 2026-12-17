import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import ledger as L  # noqa: E402
import mood_lexicon  # noqa: E402


def _chain(tmp_path):
    f = tmp_path / "p.jsonl"
    for i in range(4):
        L.append({"type": "prediction", "id": f"x{i}", "prob": 0.6}, f)
    return f


def test_chain_verifies(tmp_path):
    assert L.verify(_chain(tmp_path)) == (True, 4)


def test_editing_an_old_prediction_breaks_the_chain(tmp_path):
    f = _chain(tmp_path)
    lines = f.read_text().splitlines()
    lines[1] = lines[1].replace('"prob": 0.6', '"prob": 0.9')
    f.write_text("\n".join(lines) + "\n")
    assert L.verify(f) == (False, 1)


def test_deleting_a_prediction_breaks_the_chain(tmp_path):
    f = _chain(tmp_path)
    lines = f.read_text().splitlines()
    f.write_text("\n".join(lines[:2] + lines[3:]) + "\n")
    assert L.verify(f) == (False, 2)


def test_committed_ledger_is_intact():
    assert L.verify()[0]


def test_preregistration_matches_its_seal():
    text = (L.lab.ROOT / "research" / "PREREGISTRATION.md").read_text().splitlines(True)[:164]
    assert hashlib.sha256("".join(text).encode()).hexdigest() == L.PREREG  # deviations are appended below


def test_windows_wait_for_the_data():
    days = pd.bdate_range("2026-01-01", "2026-12-30")
    px = pd.Series(np.linspace(100, 110, len(days)), index=days)
    for kind in ("expiry_window", "turn_of_month"):
        assert L.outcome({"kind": kind, "month": "2026-12"}, px) is None  # January hasn't happened yet
        assert L.outcome({"kind": kind, "month": "2026-10"}, px)["hit"] == 1
    assert L.outcome({"kind": "big_move", "date": "2027-01-05"}, px) is None


def test_mood_lexicon():
    s = mood_lexicon.score
    assert s("Nifty crash coming?") == -1
    assert s("Market crash over! Time to buy") == 1
    assert s("No crash, bullish Nifty") == 1
    assert s("Nifty levels for tomorrow") == 0
    assert s("बाजार में तेजी") == 1
