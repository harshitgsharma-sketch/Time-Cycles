"""Forward test of Dr. Jai Madaan's 2027 market calendar (Zee Business, 18 Nov 2026).

The calls are in research/creator_calls/jai_madaan_2027_forward.csv. Each was logged before its window
opened. Run this at any time: a call whose window hasn't closed shows PENDING and its result so far.

Tests
  return_above/below_zero     the window's return has the stated sign
  return_above/below_median   the window's Nifty return ranks above/below the median of the same
                              calendar window in each year 2008-2026 (past years only, so no look-ahead)
  vol_above_median            same, for annualised daily volatility
  beats_nifty                 the asset's return minus the Nifty's over the window is positive
Defence = average of HAL and BEL (the NSE defence index has no usable history on Yahoo).
Her electronics call is not scored: there is no electronics index.

    .venv/bin/python research/jai_madaan_forward.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.sources import yahoo_daily  # noqa: E402

CALLS = ROOT / "research" / "creator_calls" / "jai_madaan_2027_forward.csv"
SYM = {"NIFTY": "^NSEI", "PHARMA": "^CNXPHARMA", "REALTY": "^CNXREALTY", "ENERGY": "^CNXENERGY",
       "SILVER_USD": "SI=F", "HAL": "HAL.NS", "BEL": "BEL.NS"}
BASE_YEARS = range(2008, 2027)


def load():
    px = {"NIFTY": yahoo_daily(SYM["NIFTY"], start="2007-06-01").dropna()}
    for k in ("PHARMA", "REALTY", "ENERGY", "SILVER_USD", "HAL", "BEL"):
        px[k] = yahoo_daily(SYM[k], start="2024-06-01").dropna()
    return px


def window(s: pd.Series, a, b):
    """Prices from the last close before the window opens to the last close inside it."""
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    before = s.loc[:a - pd.Timedelta(days=1)]
    inside = s.loc[a:b]
    if before.empty or inside.empty:
        return None
    return pd.concat([before.iloc[[-1]], inside])


def stat(s: pd.Series, a, b, kind):
    w = window(s, a, b)
    if w is None or len(w) < 3:
        return None
    if kind == "vol":
        return float(np.log(w).diff().dropna().std() * np.sqrt(252))
    return float(w.iloc[-1] / w.iloc[0] - 1)


def asset_ret(px, k, a, b):
    if k == "DEFENCE":
        r = [stat(px[x], a, b, "ret") for x in ("HAL", "BEL")]
        r = [x for x in r if x is not None]
        return sum(r) / len(r) if r else None
    return stat(px[k], a, b, "ret")


def baseline(px, a, b, kind):
    """The same calendar window in each past year."""
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    out = []
    for y in BASE_YEARS:
        if y >= a.year:
            break
        v = stat(px["NIFTY"], a.replace(year=y), b.replace(year=y + (b.year - a.year)), kind)
        if v is not None:
            out.append(v)
    return np.array(out)


def main():
    px = load()
    last = px["NIFTY"].index[-1]
    calls = pd.read_csv(CALLS)
    print(f"Nifty data to {last.date()}\n")
    done = hits = 0
    for c in calls.itertuples():
        closed = last >= pd.Timestamp(c.window_end)
        status = "CLOSED " if closed else "PENDING"
        if pd.Timestamp(c.window_start) > last:
            print(f"{c.id:4s} {status} {c.window_start}..{c.window_end} {c.asset:10s} {c.claim}  (not started)")
            continue
        if c.test.startswith("vol"):
            v = stat(px["NIFTY"], c.window_start, c.window_end, "vol")
            base = baseline(px, c.window_start, c.window_end, "vol")
            ok = v > np.median(base)
            detail = f"vol {v:.1%} vs past median {np.median(base):.1%} (pctile {np.mean(base < v):.0%})"
        elif c.test == "beats_nifty":
            r = asset_ret(px, c.asset, c.window_start, c.window_end)
            n = stat(px["NIFTY"], c.window_start, c.window_end, "ret")
            ok = r - n > 0
            detail = f"{c.asset} {r:+.1%} vs Nifty {n:+.1%}"
        else:
            r = asset_ret(px, c.asset, c.window_start, c.window_end)
            if c.test.endswith("median"):
                base = baseline(px, c.window_start, c.window_end, "ret")
                med = np.median(base)
                ok = r > med if "above" in c.test else r < med
                detail = f"return {r:+.1%} vs past median {med:+.1%} (pctile {np.mean(base < r):.0%})"
            else:
                ok = r > 0 if "above" in c.test else r < 0
                detail = f"return {r:+.1%}"
        verdict = ("HIT" if ok else "MISS") if closed else ("on track" if ok else "off track")
        print(f"{c.id:4s} {status} {c.window_start}..{c.window_end} {c.asset:10s} {c.claim}\n       {detail} -> {verdict}")
        if closed:
            done += 1
            hits += bool(ok)
    print(f"\nScored {done} of {len(calls)}: {hits} hits." + (" Coin-flip expectation is about half." if done else ""))


if __name__ == "__main__":
    main()
