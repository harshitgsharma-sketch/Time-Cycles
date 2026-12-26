import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import drive_forecasts as D  # noqa: E402

IDX = pd.bdate_range("2025-01-01", "2026-12-24")


def _stock(close):
    c = pd.Series(close, index=IDX[: len(close)], dtype=float)
    return pd.DataFrame({"close": c, "high": c * 1.01, "low": c * 0.99})


def _f(**k):
    base = {"id": "t", "made": "2025-01-01", "stock": "X", "kind": "", "start": "2025-01-01", "end": "open",
            "lo": "", "hi": "", "month": "", "confidence": "high", "claim": ""}
    base.update(k)
    return base


def test_year_high_error_and_month():
    d = _stock(np.r_[np.full(100, 100.0), 150.0, np.full(IDX.size - 101, 100.0)])
    last = d.index[-1]
    r = D.score_forecast(_f(kind="year_high", start="2025-01-01", end="2025-12-31", hi="160", month="5"), d, d["close"], last)
    assert r["actual"] == 151.5 and r["status"] == "hit" and r["month_hit"] is True  # 101st weekday of 2025 is in May


def test_range_breaks_beyond_slack_only():
    close = np.full(IDX.size, 100.0)
    close[50] = 104.0  # inside the 5% slack above 100
    d = _stock(close)
    f = _f(kind="range", start="2025-01-01", end="2025-12-31", lo="90", hi="100")
    assert D.score_forecast(f, d, d["close"], d.index[-1])["status"] == "hit"
    close[60] = 106.0
    d = _stock(close)
    assert D.score_forecast(f, d, d["close"], d.index[-1])["status"] == "miss"


def test_bull_uses_close_on_or_before_made_date():
    d = _stock(np.linspace(100, 200, IDX.size))
    r = D.score_forecast(_f(kind="bull", made="2025-01-04"), d, d["close"], d.index[-1])  # Saturday -> Friday's close
    assert r["entry_date"] == "2025-01-03" and r["status"] == "hit"


def test_reach_open_vs_missed():
    d = _stock(np.full(IDX.size, 100.0))
    last = d.index[-1]
    assert D.score_forecast(_f(kind="reach_above", hi="120"), d, d["close"], last)["status"] == "not yet"
    assert D.score_forecast(_f(kind="reach_above", hi="120", end="2025-06-30"), d, d["close"], last)["status"] == "miss"


def test_swing_flags_marks_isolated_peak():
    c = pd.Series(np.r_[np.arange(30.0), np.arange(30.0)[::-1]], index=IDX[:60])
    flags = D.swing_flags(c)
    assert flags.iloc[29] and flags.sum() == 2  # the peak at 29 and the tied value at 30
