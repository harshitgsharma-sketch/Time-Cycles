"""The expiry-to-month-start window, for the Seasons and Turns dashboard (research/FLOW_CYCLES.md).

Window: from the trading day after the monthly index F&O expiry (last Thursday until Aug 2025, last Tuesday since Sep 2025)
to the 3rd trading day of the next month. Computes:
  - in-window vs outside returns and share of all gains, by era (to Mar 2016, Apr 2016 on, since the Tuesday switch)
  - average return on each trading day from 10 before to 10 after expiry
  - the same-length window slid -15..+15 trading days (does the real placement stand out?)
  - year by year: in-window vs outside
  - the next six windows (dates projected from weekdays; NSE holidays can move them by a day)

    .venv/bin/python research/expiry_window.py     -> research/out/expiry_window.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from cycles.sources import yahoo_daily  # noqa: E402
import flows_calendar as F  # noqa: E402

OUT = ROOT / "research" / "out" / "expiry_window.json"
TUESDAY = pd.Timestamp("2025-09-01")


def window_mask(days: pd.DatetimeIndex) -> tuple[np.ndarray, list[int]]:
    n = len(days)
    ex = F.expiry_days(days)
    ym = days.to_period("M")
    pos = pd.Series(range(n), index=days).groupby(ym).rank(method="first").values
    m = np.zeros(n, bool)
    for i in ex:
        j = i + 1
        while j < n and not (days[j].to_period("M") != days[i].to_period("M") and pos[j] > 3):
            m[j] = True
            j += 1
    return m, ex


def stats(r: pd.Series, m: np.ndarray, sel: np.ndarray) -> dict:
    a, b = r[sel & m], r[sel & ~m]
    tot = a.sum() + b.sum()
    return {"days": int(sel.sum()), "share_of_days": round(float((sel & m).sum() / sel.sum()), 3),
            "in_pct_yr": round(float(a.mean() * 252 * 100), 1), "out_pct_yr": round(float(b.mean() * 252 * 100), 1),
            "share_of_gains": round(float(a.sum() / tot), 2) if tot > 0 else None,
            "windows": int(np.sum(np.diff(np.concatenate([[0], (sel & m).astype(int)])) == 1))}


def analyse(px: pd.Series, name: str) -> dict:
    r = np.log(px).diff().dropna()
    days = r.index
    m, ex = window_mask(days)
    eras = {"All": np.ones(len(r), bool), "To Mar 2016": days < "2016-04-01", "Apr 2016 on": days >= "2016-04-01",
            "Since Tuesday expiry (Sep 2025)": days >= TUESDAY}
    out = {"name": name, "start": f"{days[0]:%Y-%m-%d}", "end": f"{days[-1]:%Y-%m-%d}",
           "eras": {k: stats(r, m, v) for k, v in eras.items()}}
    # average return by trading day relative to expiry
    rel = {}
    for k in range(-10, 11):
        vals = [r.iloc[i + k] for i in ex if 0 <= i + k < len(r)]
        rel[k] = round(float(np.mean(vals) * 100), 3)
    out["by_day_vs_expiry"] = rel
    out["all_days_avg_pct"] = round(float(r.mean() * 100), 3)
    x = r.values * 252 * 100
    out["shifted"] = {k: round(float(x[np.roll(m, k)].mean()), 1) for k in range(-15, 16)}
    yr = pd.Series(r.values, index=days)
    yin = yr[m].groupby(yr[m].index.year).mean() * 252 * 100
    yout = yr[~m].groupby(yr[~m].index.year).mean() * 252 * 100
    out["by_year"] = {int(y): [round(float(yin.get(y, np.nan)), 1), round(float(yout.get(y, np.nan)), 1)] for y in sorted(set(yin.index) | set(yout.index))}
    out["years_window_beat_rest"] = f"{int((yin > yout.reindex(yin.index)).sum())}/{len(yin)}"
    return out


def upcoming(n=6) -> list[dict]:
    rows = []
    start = pd.Timestamp.today().normalize()
    for p in pd.period_range(start, start + pd.DateOffset(months=n + 1), freq="M"):
        end = p.end_time.normalize()
        exp = end - pd.Timedelta(days=(end.weekday() - 1) % 7)            # last Tuesday
        bdays = pd.bdate_range(exp + pd.Timedelta(days=1), exp + pd.Timedelta(days=20))
        nxt = [d for d in bdays if d.to_period("M") != p][:3]
        if exp >= start and nxt:
            rows.append({"expiry": f"{exp:%a %d %b %Y}", "window": f"{bdays[0]:%d %b} – {nxt[-1]:%d %b %Y}",
                         "trading_days": int(len([d for d in bdays if d <= nxt[-1]]))})
        if len(rows) >= n:
            break
    return rows


def main() -> None:
    res = {"nifty": analyse(yahoo_daily("^NSEI", start="2007-01-01").dropna(), "Nifty 50"),
           "sensex": analyse(yahoo_daily("^BSESN", start="2000-07-01").dropna(), "Sensex"),
           "upcoming": upcoming()}
    OUT.write_text(json.dumps(res, indent=1))
    for k in ("nifty", "sensex"):
        print(k, json.dumps(res[k]["eras"]), res[k]["years_window_beat_rest"])
    print(res["upcoming"])


if __name__ == "__main__":
    main()
