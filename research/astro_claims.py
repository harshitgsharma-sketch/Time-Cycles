"""Tests of claims from financial-astrology YouTubers (see research/ASTRO_CREATORS.md).

  1. Moon nakshatra trading      [Groww More, Kaalabiravaa, Harshubh Shah] the Moon's sidereal nakshatra (27 lunar
                                  mansions, ~1 day each) sets the day's direction. Tests: (a) do daily returns differ
                                  across the 27 nakshatras (F statistic)? (b) the practitioner's way: pick the 9 best
                                  nakshatras in the first half, trade only those days in the second half.
                                  Null: the nakshatra sequence shifted by a random number of days (keeps the
                                  market's own clustering), 5,000 draws.
  2. Bayer's Venus rule          [Bramesh, after George Bayer] big moves come when Venus's heliocentric latitude
                                  is near 0 deg or near 3 deg. Statistic: average absolute move on those days and the
                                  next day vs other days. Same shifted-series null.
  3. Dated astrology calls       a handful of specific public calls checked against the Nifty.

Data: Yahoo ^NSEI daily closes (Sep 2007 on) and ^BSESN (Sensex, Jul 1997 on, as a longer check).
Ephemeris: PyEphem, positions at 10:00 IST, Lahiri ayanamsa (same as research/ephemeris.py).

    .venv/bin/python research/astro_claims.py     -> research/out/astro_claims.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import ephem
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from cycles.sources import yahoo_daily  # noqa: E402
from ephemeris import lahiri  # noqa: E402

RNG = np.random.default_rng(27)
N_NULL = 5000
OUT = ROOT / "research" / "out" / "astro_claims.json"


def sky(dates: pd.DatetimeIndex) -> pd.DataFrame:
    rows = []
    for d in dates:
        t = ephem.Date((d + pd.Timedelta(hours=4, minutes=30)).to_pydatetime())  # 10:00 IST
        m = ephem.Moon(t)
        lon = math.degrees(ephem.Ecliptic(m).lon)
        sid = (lon - lahiri(d)) % 360
        v = ephem.Venus(t)
        rows.append({"nak": int(sid // (360 / 27)), "venus_hlat": math.degrees(v.hlat)})
    return pd.DataFrame(rows, index=dates)


def shifted(labels: np.ndarray, k: int) -> np.ndarray:
    return np.roll(labels, k)


def f_stat(r: np.ndarray, g: np.ndarray, n: int = 27) -> float:
    means = np.array([r[g == i].mean() if (g == i).any() else 0 for i in range(n)])
    cnt = np.array([(g == i).sum() for i in range(n)])
    return float((cnt * (means - r.mean()) ** 2).sum() / (n - 1) / r.var())


def test_nakshatra(px: pd.Series, name: str) -> dict:
    r = np.log(px).diff().dropna()
    s = sky(r.index)
    g, x = s["nak"].values, r.values
    real_f = f_stat(x, g)
    shifts = RNG.integers(30, len(x) - 30, N_NULL)
    null_f = np.array([f_stat(x, shifted(g, k)) for k in shifts[:1000]])
    # practitioner test: best 9 nakshatras in the first half, traded in the second half
    half = len(x) // 2
    def oos(gg):
        m1 = pd.Series(x[:half]).groupby(gg[:half]).mean()
        best = m1.nlargest(9).index.values
        sel = np.isin(gg[half:], best)
        return x[half:][sel].mean() - x[half:][~sel].mean()
    real_oos = oos(g)
    null_oos = np.array([oos(shifted(g, k)) for k in shifts])
    by = pd.Series(x).groupby(g).agg(["mean", "count"])
    return {"market": name, "days": len(x), "from": f"{r.index[0]:%Y-%m-%d}",
            "F": round(real_f, 3), "p_F": round(float((null_f >= real_f).mean()), 3),
            "oos_best9_minus_rest_bp_per_day": round(real_oos * 1e4, 2),
            "p_oos": round(float((null_oos >= real_oos).mean()), 3),
            "best_nak_mean_bp": round(by["mean"].max() * 1e4, 1), "worst_nak_mean_bp": round(by["mean"].min() * 1e4, 1),
            "all_days_mean_bp": round(x.mean() * 1e4, 2)}


def test_venus(px: pd.Series, name: str, tol: float = 0.15) -> dict:
    r = np.log(px).diff().dropna()
    s = sky(r.index)
    h = s["venus_hlat"].values
    ev = (np.abs(h) < tol) | (np.abs(np.abs(h) - 3.0) < tol)
    a = np.abs(r.values)
    two = a + np.roll(a, -1)                   # move on the day and the next day
    two[-1] = np.nan
    def stat(e):
        return np.nanmean(two[e]) / np.nanmean(two[~e])
    real = stat(ev)
    shifts = RNG.integers(30, len(a) - 30, N_NULL)
    null = np.array([stat(np.roll(ev, k)) for k in shifts])
    return {"market": name, "event_days": int(ev.sum()), "share_of_days": round(float(ev.mean()), 3),
            "move_ratio_event_vs_other": round(float(real), 3), "p": round(float((null >= real).mean()), 3)}


CALLS = [
    # who, made, claim, check window start, window end, what would count as right
    ("Prashant Kapoor (AstroKapoor)", "2025-09-18", "Market 'starts to boom' after ~23 Nov 2025", "2025-11-21", "2026-05-22", "up"),
    ("Prof. Krish Murali Eswar (KP astrology, Astro Learn)", "2026-06", "Nifty falls 30% (worst case 70%) between 4 Aug 2026 and 12 Apr 2027", "2026-08-03", None, "fall30"),
    ("Naresh Kumar (Astro Naresh)", "2025-09-27", "A long, worldwide fall starts on 16 Nov 2026 (+-48 h); 'no question' of a green candle that day", "2026-11-13", None, "down"),
    ("Kaalabiravaa Financial Astrology", "2026-11-15", "Ketu pattern: Nifty all-time high in November 2026, then a 30-40% rally", "2026-11-14", "2026-11-30", "ath"),
]


def check_calls(px: pd.Series) -> list[dict]:
    out = []
    for who, made, claim, a, b, kind in CALLS:
        s = px[:a]
        p0 = float(s.iloc[-1])
        w = px[a:b] if b else px[a:]
        w = w.iloc[1:]
        last = float(w.iloc[-1])
        row = {"who": who, "made": made, "claim": claim, "entry": f"{s.index[-1]:%Y-%m-%d} {p0:,.0f}",
               "latest_in_window": f"{w.index[-1]:%Y-%m-%d} {last:,.0f} ({last / p0 - 1:+.1%})",
               "low": f"{w.min():,.0f} ({w.min() / p0 - 1:+.1%})", "high": f"{w.max():,.0f} ({w.max() / p0 - 1:+.1%})"}
        if kind == "ath":
            prior = float(px[:a].max())
            row["verdict"] = "right" if w.max() > prior else f"wrong: November high {w.max():,.0f} below the record {prior:,.0f}"
        elif kind == "fall30":
            row["verdict"] = ("right" if w.min() <= 0.7 * p0 else
                              f"not yet: worst fall {w.min() / p0 - 1:+.1%}; Nifty now {last / p0 - 1:+.1%} from the start (window open to 12 Apr 2027)")
        elif kind == "down":
            d16 = px["2026-11-16":"2026-11-18"]
            row["nov16_18"] = {f"{k:%d %b}": f"{v:,.0f}" for k, v in d16.items()}
            row["verdict"] = "right" if last < p0 else f"wrong so far: Nifty {last / p0 - 1:+.1%} since; 16 Nov closed up"
        else:
            row["verdict"] = "right" if last > p0 else f"wrong: {last / p0 - 1:+.1%} six months later"
        out.append(row)
    return out


def main() -> None:
    nifty = yahoo_daily("^NSEI", start="2007-01-01")
    sensex = yahoo_daily("^BSESN", start="1997-01-01")
    res = {
        "nakshatra_nifty": test_nakshatra(nifty, "Nifty 2007-"),
        "nakshatra_sensex": test_nakshatra(sensex, "Sensex 1997-"),
        "venus_bayer_nifty": test_venus(nifty, "Nifty 2007-"),
        "venus_bayer_sensex": test_venus(sensex, "Sensex 1997-"),
        "calls": check_calls(nifty),
    }
    OUT.write_text(json.dumps(res, indent=1, default=str))
    for k, v in res.items():
        print(k, json.dumps(v, default=str)[:700])


if __name__ == "__main__":
    main()
