"""Forced-flow calendar: dates on which someone predictable has to buy, sell or move cash (research/FLOW_CYCLES.md).

Events and the claim tested (window in trading days; sign = direction the flow story predicts for the index):
  F&O monthly expiry week    Mon of expiry week .. expiry day     roll-over / unwinding pressure        (two-sided)
  After expiry               5 days after expiry                  new-series positioning                (two-sided)
  MSCI rebalance             5 days up to the effective close     passive selling/buying into the close (two-sided)
  Advance-tax drain          5 days up to 15 Jun/Sep/Dec/Mar      companies pull cash -> tight liquidity (-)
  Quarter-end dressing       last 5 days of each quarter          funds mark up holdings                (+)
  New quarter                first 5 days of each quarter         dressing unwinds                      (-)
  March tax-loss selling     last 10 days of March                individuals book losses for tax       (-)
  April rebound              first 10 days of April               money comes back                      (+)
  December FII books         last 10 days of December             foreign funds close their year        (two-sided)
  Union Budget               5 days around Budget day             policy uncertainty                    (two-sided; volatility too)
  Early-month SIP inflows    first 10 trading days of the month   SIP debits cluster on the 1st-10th    (+); compared before and
                                                                  after 2016, when monthly SIP flows took off (mechanism check)
Null: the same number of windows placed at random trading days within the same calendar year (keeps the era's
trend and volatility), 5,000 draws. Results for the Nifty (Sep 2007-) and the Sensex (Jul 1997-), each split in halves.
Holm correction across the events.

    .venv/bin/python research/flows_calendar.py     -> research/out/flows_calendar.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.sources import yahoo_daily  # noqa: E402
from cycles.stats import holm  # noqa: E402

RNG = np.random.default_rng(15)
N_NULL = 5000
OUT = ROOT / "research" / "out" / "flows_calendar.json"

# Union Budget dates (Lok Sabha): end-Feb until 2016, 1 Feb from 2017; interim budgets in election years.
BUDGETS = ["1997-02-28", "1998-06-01", "1999-02-27", "2000-02-29", "2001-02-28", "2002-02-28", "2003-02-28", "2004-07-08",
           "2005-02-28", "2006-02-28", "2007-02-28", "2008-02-29", "2009-07-06", "2010-02-26", "2011-02-28", "2012-03-16",
           "2013-02-28", "2014-07-10", "2015-02-28", "2016-02-29", "2017-02-01", "2018-02-01", "2019-07-05", "2020-02-01",
           "2021-02-01", "2022-02-01", "2023-02-01", "2024-07-23", "2025-02-01", "2026-02-01"]


def on_or_before(days: pd.DatetimeIndex, d: pd.Timestamp) -> int:
    return int(days.searchsorted(d, side="right") - 1)


def on_or_after(days: pd.DatetimeIndex, d: pd.Timestamp) -> int:
    return int(days.searchsorted(d, side="left"))


def expiry_days(days: pd.DatetimeIndex) -> list[int]:
    """Monthly index F&O expiry: last Thursday of the month (NSE) until Aug 2025, last Tuesday from Sep 2025;
    moved to the previous trading day on holidays. Index F&O started Jun 2000."""
    out = []
    for p in pd.period_range(max(days[0], pd.Timestamp("2000-06-01")), days[-1], freq="M"):
        end = p.end_time.normalize()
        wd = 3 if end < pd.Timestamp("2025-09-01") else 1
        d = end - pd.Timedelta(days=(end.weekday() - wd) % 7)
        i = on_or_before(days, d)
        if i >= 0 and days[i].to_period("M") == p:
            out.append(i)
    return out


def windows(days: pd.DatetimeIndex) -> dict[str, list[tuple[int, int]]]:
    """Each event: list of (start, end) trading-day positions, inclusive."""
    n = len(days)
    W: dict[str, list[tuple[int, int]]] = {}
    ex = expiry_days(days)
    W["F&O expiry week"] = [(max(0, i - days[i].weekday() if days[i].weekday() >= 1 else i), i) for i in ex]
    W["F&O expiry week"] = [(max(0, i - 4), i) for i in ex]
    W["5 days after expiry"] = [(i + 1, min(n - 1, i + 5)) for i in ex if i + 1 < n]
    msci = []
    for p in pd.period_range(days[0], days[-1], freq="M"):
        if p.month in (2, 5, 8, 11):
            i = on_or_before(days, p.end_time.normalize())
            if days[i].to_period("M") == p:
                msci.append((max(0, i - 4), i))
    W["MSCI rebalance (5 days to effective close)"] = msci
    tax = []
    for y in range(days[0].year, days[-1].year + 1):
        for m in (3, 6, 9, 12):
            d = pd.Timestamp(y, m, 15)
            if days[0] <= d <= days[-1]:
                i = on_or_before(days, d)
                tax.append((max(0, i - 4), i))
    W["Advance-tax drain (5 days to the 15th)"] = tax
    qe, qs = [], []
    for p in pd.period_range(days[0], days[-1], freq="Q"):
        i = on_or_before(days, p.end_time.normalize())
        if 0 <= i and days[i].to_period("Q") == p:
            qe.append((max(0, i - 4), i))
            if i + 5 < n:
                qs.append((i + 1, i + 5))
    W["Quarter-end (last 5 days)"] = qe
    W["New quarter (first 5 days)"] = qs
    mar, apr, dec = [], [], []
    for y in range(days[0].year, days[-1].year + 1):
        i = on_or_before(days, pd.Timestamp(y, 3, 31))
        if i >= 9 and days[i].month == 3:
            mar.append((i - 9, i))
            if i + 10 < n:
                apr.append((i + 1, i + 10))
        j = on_or_before(days, pd.Timestamp(y, 12, 31))
        if j >= 9 and days[j].month == 12 and days[j].year == y:
            dec.append((j - 9, j))
    W["March tax-loss window (last 10 days)"] = mar
    W["April rebound (first 10 days)"] = apr
    W["December FII year-end (last 10 days)"] = dec
    bud = []
    for b in BUDGETS:
        d = pd.Timestamp(b)
        if days[0] <= d <= days[-1]:
            i = on_or_after(days, d)
            bud.append((max(0, i - 2), min(n - 1, i + 2)))
    W["Union Budget (+-2 days)"] = bud
    early = []
    for p in pd.period_range(days[0], days[-1], freq="M"):
        i = on_or_after(days, p.start_time)
        if i < n and days[i].to_period("M") == p:
            early.append((i, min(n - 1, i + 9)))
    W["Early-month SIP window (first 10 days)"] = early
    return W


SIGN = {"Advance-tax drain (5 days to the 15th)": -1, "Quarter-end (last 5 days)": +1, "New quarter (first 5 days)": -1,
        "March tax-loss window (last 10 days)": -1, "April rebound (first 10 days)": +1,
        "Early-month SIP window (first 10 days)": +1}


def window_stat(r: np.ndarray, wins: list[tuple[int, int]]) -> tuple[float, float]:
    """Average daily return and average |daily return| inside the windows (overlaps counted once)."""
    m = np.zeros(len(r), bool)
    for a, b in wins:
        m[a:b + 1] = True
    return float(r[m].mean()), float(np.abs(r[m]).mean())


def random_wins(days: pd.DatetimeIndex, wins: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Same windows moved to a random start within the same calendar year."""
    years = days.year.values
    out = []
    for a, b in wins:
        y = years[a]
        idx = np.where(years == y)[0]
        L = b - a
        lo, hi = idx[0], idx[-1] - L
        s = int(RNG.integers(lo, max(lo + 1, hi + 1)))
        out.append((s, s + L))
    return out


def test_market(px: pd.Series, name: str) -> dict:
    r = np.log(px).diff().dropna()
    days = r.index
    x = r.values * 100
    W = windows(days)
    res = {}
    for ev, wins in W.items():
        real_r, real_v = window_stat(x, wins)
        base_r, base_v = float(x.mean()), float(np.abs(x).mean())
        nr, nv = [], []
        for _ in range(N_NULL):
            rw = random_wins(days, wins)
            a, b = window_stat(x, rw)
            nr.append(a)
            nv.append(b)
        nr, nv = np.array(nr), np.array(nv)
        s = SIGN.get(ev, 0)
        if s > 0:
            p = float((np.sum(nr >= real_r) + 1) / (N_NULL + 1))
        elif s < 0:
            p = float((np.sum(nr <= real_r) + 1) / (N_NULL + 1))
        else:
            p = float((np.sum(np.abs(nr - nr.mean()) >= abs(real_r - nr.mean())) + 1) / (N_NULL + 1))
        pv = float((np.sum(np.abs(nv - nv.mean()) >= abs(real_v - nv.mean())) + 1) / (N_NULL + 1))
        mid = days[len(days) // 2]
        halves = {}
        for lab, keep in ((f"{days[0].year}-{mid.year - 1}", lambda w: days[w[0]] < mid), (f"{mid.year}-{days[-1].year}", lambda w: days[w[0]] >= mid)):
            ww = [w for w in wins if keep(w)]
            if ww:
                hr, _ = window_stat(x, ww)
                sel = (days < mid) if lab.startswith(str(days[0].year)) else (days >= mid)
                halves[lab] = round((hr - float(x[sel].mean())) * 100, 1)
        res[ev] = {"windows": len(wins), "claim": {1: "up", -1: "down", 0: "either way"}[s],
                   "excess_bp_per_day": round((real_r - float(nr.mean())) * 100, 1),
                   "all_days_bp": round(base_r * 100, 1), "p": round(p, 4),
                   "abs_move_vs_random": round(real_v / float(nv.mean()), 3), "p_volatility": round(pv, 4),
                   "halves_excess_bp_vs_all_days": halves}
    ps = holm([v["p"] for v in res.values()])
    for (k, v), a in zip(res.items(), ps):
        v["p_holm"] = round(float(a), 3)
    # Mechanism check for SIPs: early-month excess before vs after Apr 2016 (monthly SIP data starts; flows grew ~10x)
    early = W["Early-month SIP window (first 10 days)"]
    out = {}
    for lab, cond in (("before Apr 2016", lambda w: days[w[0]] < pd.Timestamp("2016-04-01")), ("Apr 2016 on", lambda w: days[w[0]] >= pd.Timestamp("2016-04-01"))):
        ww = [w for w in early if cond(w)]
        sel = (days < pd.Timestamp("2016-04-01")) if lab.startswith("before") else (days >= pd.Timestamp("2016-04-01"))
        if ww:
            hr, _ = window_stat(x, ww)
            out[lab] = round((hr - float(x[sel].mean())) * 100, 1)
    res["_sip_era_check_excess_bp"] = out
    return {"market": name, "from": f"{days[0]:%Y-%m-%d}", "events": res}


def main() -> None:
    res = {"nifty": test_market(yahoo_daily("^NSEI", start="2007-01-01").dropna(), "Nifty 2007-"),
           "sensex": test_market(yahoo_daily("^BSESN", start="1997-01-01").dropna(), "Sensex 1997-")}
    OUT.write_text(json.dumps(res, indent=1))
    for mk, v in res.items():
        print(v["market"])
        for ev, e in v["events"].items():
            if ev.startswith("_"):
                print("  ", ev, e)
                continue
            print(f"  {ev:44s} n{e['windows']:4d} excess {e['excess_bp_per_day']:+6.1f}bp/day p{e['p']:.3f} holm{e['p_holm']:.2f} "
                  f"| vol x{e['abs_move_vs_random']:.2f} p{e['p_volatility']:.3f} | halves {e['halves_excess_bp_vs_all_days']}")


if __name__ == "__main__":
    main()
