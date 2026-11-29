"""Nifty 50 calendar cycles at four scales: week, month, quarter, year.

Two questions at each scale:
  1. Shape: is there a repeating profile within the week / month / quarter / year, in returns or in
     volatility (size of daily moves)? Measured as the spread between the profile's buckets.
  2. Events: do the Indian market's own dated events at that scale matter (F&O expiries, turn of month,
     quarter-end, results season, Union Budget, fiscal year, January, election cycle)?

Null: block shuffle. The daily series is cut into 20-day blocks whose order is shuffled while the
calendar labels stay put, so calm and stormy spells survive but their alignment with the calendar is
broken. Every test is also run on 1990–2007 and 2008–2026 separately; Holm correction within each family.

Run: .venv/bin/python research/nifty_calendar.py  -> research/out/calendar.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.stats import holm  # noqa: E402

OUT = ROOT / "research" / "out"
RNG = np.random.default_rng(11)
N = 2000
BLOCK = 20
HALVES = {"1990–2007": ("1990-01-01", "2007-12-31"), "2008–2026": ("2008-01-01", "2026-12-31")}

# Union Budget presentation dates (full budgets; interim budgets excluded). Before 2017 the budget was on the
# last working day of February, except post-election years (July) and a few March dates. A ±5-day window makes
# a one-day slip in this list harmless.
BUDGETS = ["1991-07-24", "1992-02-29", "1993-02-27", "1994-02-28", "1995-03-15", "1996-07-22", "1997-02-28", "1998-06-01",
           "1999-02-27", "2000-02-29", "2001-02-28", "2002-02-28", "2003-02-28", "2004-07-08", "2005-02-28", "2006-02-28",
           "2007-02-28", "2008-02-29", "2009-07-06", "2010-02-26", "2011-02-28", "2012-03-16", "2013-02-28", "2014-07-10",
           "2015-02-28", "2016-02-29", "2017-02-01", "2018-02-01", "2019-07-05", "2020-02-01", "2021-02-01", "2022-02-01",
           "2023-02-01", "2024-07-23", "2025-02-01", "2026-02-01"]
ELECTION_YEARS = [1991, 1996, 1998, 1999, 2004, 2009, 2014, 2019, 2024]   # Lok Sabha results
EXPIRY_SWITCH = pd.Timestamp("2025-09-01")      # NSE moved Nifty expiries from Thursday to Tuesday
WEEKLY_START = pd.Timestamp("2019-02-11")       # Nifty weekly options launched
MONTHLY_START = pd.Timestamp("2000-06-12")      # Nifty futures launched


# ---------------------------------------------------------------- data

def load():
    px = pd.read_csv(ROOT / "data" / "nse" / "nifty50_close_daily.csv", index_col=0, parse_dates=True)["close"]
    r = np.log(px).diff().dropna() * 100
    return px, r


# ---------------------------------------------------------------- nulls

def _blocks(n):
    starts = np.arange(0, n, BLOCK)
    return [np.arange(s, min(s + BLOCK, n)) for s in starts]


def block_test(values, labels, stat, n=N):
    """p-value of stat(values, labels) vs values re-ordered by shuffled 20-day blocks."""
    v, lab = np.asarray(values, float), np.asarray(labels)
    obs = stat(v, lab)
    bl = _blocks(len(v))
    sims = np.empty(n)
    for i in range(n):
        order = RNG.permutation(len(bl))
        sims[i] = stat(v[np.concatenate([bl[j] for j in order])], lab)
    return float(obs), float((np.sum(np.abs(sims) >= abs(obs)) + 1) / (n + 1))


def diff_stat(v, lab):
    a, b = v[lab == 1], v[lab == 0]
    return a.mean() - b.mean() if len(a) and len(b) else 0.0


def spread_stat(v, lab):
    m = v.mean()
    return float(sum((lab == g).sum() * (v[lab == g].mean() - m) ** 2 for g in np.unique(lab)))


def run(r, labels, kind, name, unit_scale=1.0, groups=None, mask=None):
    """One test on returns and on volatility, full sample and both halves."""
    lab = pd.Series(np.asarray(labels), index=r.index)
    keep = lab.notna() if mask is None else (lab.notna() & mask)
    rr, ll = r[keep], lab[keep]
    if kind == "diff":
        ll = ll.astype(int)
    stat = diff_stat if kind == "diff" else spread_stat
    out = {"name": name, "kind": kind, "days": int(len(rr))}
    for what, vals in (("returns", rr), ("volatility", rr.abs())):
        o, p = block_test(vals.values, ll.values, stat)
        row = {"p": round(p, 4)}
        if kind == "diff":
            row["in"] = round(float(vals[ll == 1].mean()), 4)
            row["out"] = round(float(vals[ll == 0].mean()), 4)
            row["share_in"] = round(float((ll == 1).mean()), 3)
        else:
            g = vals.groupby(ll.values)
            row["means"] = {str(k): round(float(x), 4) for k, x in g.mean().items()}
            row["se"] = {str(k): round(float(x), 4) for k, x in g.sem().items()}
            row["n"] = {str(k): int(x) for k, x in g.size().items()}
        for h, (a, b) in HALVES.items():
            m = (vals.index >= a) & (vals.index <= b)
            if m.sum() > 200 and len(np.unique(ll.values[m])) > 1:
                o_h, p_h = block_test(vals.values[m], ll.values[m], stat, n=1000)
                row[h] = {"p": round(p_h, 4)} | ({"in_minus_out": round(float(o_h), 4)} if kind == "diff" else {})
        out[what] = row
    return out


# ---------------------------------------------------------------- labels

def trading_positions(idx):
    s = pd.Series(range(len(idx)), index=idx)
    ym = idx.to_period("M")
    pos = s.groupby(ym).rank(method="first").astype(int).values
    cnt = s.groupby(ym).transform("size").values
    yq = idx.to_period("Q")
    qpos = s.groupby(yq).rank(method="first").astype(int).values
    qcnt = s.groupby(yq).transform("size").values
    return pos, cnt, qpos, qcnt


def expiry_days(idx, weekly=False):
    """Nifty F&O expiry days actually traded: last Thursday of the month (Tuesday from Sep 2025), or each
    week's Thursday/Tuesday for weekly options; moved to the previous trading day on holidays."""
    days = set(idx)
    out = []
    if weekly:
        d = WEEKLY_START
        while d <= idx[-1]:
            wd = 1 if d >= EXPIRY_SWITCH else 3
            t = d + pd.Timedelta(days=(wd - d.dayofweek) % 7)
            while t not in days and t > d - pd.Timedelta(days=3):
                t -= pd.Timedelta(days=1)
            if t in days and t >= WEEKLY_START:
                out.append(t)
            d += pd.Timedelta(days=7)
    else:
        for per in pd.period_range(MONTHLY_START, idx[-1], freq="M"):
            end = per.to_timestamp(how="end").normalize()
            wd = 1 if end >= EXPIRY_SWITCH else 3
            t = end - pd.Timedelta(days=(end.dayofweek - wd) % 7)
            while t not in days and t.month == per.month:
                t -= pd.Timedelta(days=1)
            if t in days:
                out.append(t)
    return pd.DatetimeIndex(sorted(set(out)))


def window(idx, dates, before, after):
    lab = np.zeros(len(idx), int)
    for d in dates:
        i = idx.searchsorted(pd.Timestamp(d))
        lab[max(0, i - before):min(len(idx), i + after + 1)] = 1
    return lab


# ---------------------------------------------------------------- tests

def shapes(r):
    idx = r.index
    pos, cnt, qpos, qcnt = trading_positions(idx)
    back = cnt - pos  # 0 = last day
    mbin = np.select([pos <= 5, pos <= 10, pos <= 15, back < 5], ["1: days 1–5", "2: days 6–10", "3: days 11–15", "5: last 5 days"], "4: rest")
    week_of_q = np.minimum((qpos - 1) // 5 + 1, 13)
    return [
        # Weekend special sessions (e.g. Muhurat trading) are left out of the weekday profile.
        ("week", run(r, np.where(idx.dayofweek < 5, idx.dayofweek, np.nan), "spread", "Day of the week")),
        ("month", run(r, mbin, "spread", "Part of the month (trading days)")),
        ("quarter", run(r, week_of_q, "spread", "Week of the quarter (1–13)")),
        ("year", run(r, idx.month.values, "spread", "Month of the year")),
    ]


def events(r, px):
    idx = r.index
    pos, cnt, qpos, qcnt = trading_positions(idx)
    back = cnt - pos
    qback = qcnt - qpos
    mexp = expiry_days(idx)
    wexp = expiry_days(idx, weekly=True)
    is_mexp = np.isin(idx, mexp).astype(int)
    exp_week = np.zeros(len(idx), int)
    after_exp = np.zeros(len(idx), int)
    for d in mexp:
        i = idx.get_loc(d)
        exp_week[max(0, i - 4):i + 1] = 1
        if i + 1 < len(idx):
            after_exp[i + 1] = 1
    is_wexp = np.isin(idx, wexp).astype(int)
    post = pd.Series(idx >= MONTHLY_START, index=idx)
    postw = pd.Series(idx >= WEEKLY_START, index=idx)
    q_end = np.isin(idx.month, [3, 6, 9, 12])
    days_after_q = np.array([(d - (d.to_period("Q") - 1).to_timestamp(how="end")).days for d in idx])
    results = ((days_after_q >= 10) & (days_after_q <= 45)).astype(int)
    tests = {
        "week": [
            run(r, is_wexp, "diff", "Weekly expiry day (2019–)", mask=postw),
            run(r, (idx.dayofweek == 0).astype(int), "diff", "Monday vs other days", mask=pd.Series(idx.dayofweek < 5, index=idx)),
        ],
        "month": [
            run(r, ((pos <= 3) | (back == 0)).astype(int), "diff", "Turn of the month (last day + first 3)"),
            run(r, (pos <= 5).astype(int), "diff", "First 5 trading days (salary and SIP inflows)"),
            run(r, is_mexp, "diff", "Monthly expiry day (2000–)", mask=post),
            run(r, exp_week, "diff", "Expiry week (5 days to monthly expiry)", mask=post),
            run(r, after_exp, "diff", "Day after monthly expiry (overlaps turn of month)", mask=post),
            # The day after the last-Thursday expiry is often itself a turn-of-month day, so check each without the other.
            run(r, after_exp, "diff", "Day after expiry, turn-of-month days removed",
                mask=post & pd.Series(~((pos <= 3) | (back == 0)) | (after_exp == 1), index=idx) & pd.Series(~(((pos <= 3) | (back == 0)) & (after_exp == 1)), index=idx)),
            run(r, ((pos <= 3) | (back == 0)).astype(int), "diff", "Turn of month, days after expiry removed",
                mask=pd.Series(after_exp == 0, index=idx)),
            run(r, (pos <= np.ceil(cnt / 2)).astype(int), "diff", "First half vs second half of the month"),
        ],
        "quarter": [
            run(r, (q_end & (back < 5)).astype(int), "diff", "Last 5 days of a quarter (window dressing)"),
            run(r, (qpos <= 5).astype(int), "diff", "First 5 days of a quarter"),
            run(r, results, "diff", "Results season (10–45 days after quarter end)"),
            run(r, ((idx.month - 1) % 3 + 1).astype(int), "spread", "Month within the quarter (1st, 2nd, 3rd)"),
            run(r, idx.quarter.values, "spread", "Quarter of the year"),
        ],
        "year": [
            run(r, window(idx, BUDGETS, 5, 5), "diff", "Union Budget (±5 trading days)"),
            run(r, window(idx, BUDGETS, 20, -1), "diff", "Pre-Budget run-up (20 days before)"),
            run(r, np.isin(idx.month, [4]).astype(int), "diff", "April (start of fiscal year)"),
            run(r, np.isin(idx.month, [11, 12, 1, 2, 3, 4]).astype(int), "diff", "Nov–Apr vs May–Oct (Sell in May)"),
            run(r, np.isin(idx.month, [12]).astype(int), "diff", "December (year-end)"),
        ],
    }
    for k, rows in tests.items():
        for what in ("returns", "volatility"):
            adj = holm([t[what]["p"] for t in rows])
            for t, a in zip(rows, adj):
                t[what]["p_adj"] = round(float(a), 4)
    return tests, {"monthly_expiries": int(len(mexp)), "weekly_expiries": int(len(wexp)),
                   "last_monthly": f"{mexp[-1]:%Y-%m-%d}", "last_weekly": f"{wexp[-1]:%Y-%m-%d}"}


def yearly(px, eras=None):
    """Year-level patterns. Only 35 full years, so most of these are descriptive."""
    y = px.resample("YE").last()
    yr = (y.pct_change() * 100).dropna()
    yr.index = yr.index.year
    yr = yr[yr.index >= 1991]
    m = px.resample("ME").last()
    mr = (m.pct_change() * 100).dropna()
    out = {"calendar_years": {int(k): round(float(v), 1) for k, v in yr.items()}}

    # January barometer: does January's move predict February–December?
    jan, rest = [], []
    for yv in range(1991, 2026):
        j = mr[(mr.index.year == yv) & (mr.index.month == 1)]
        e = y[y.index.year == yv]
        if len(j) and len(e):
            jan_end = m[(m.index.year == yv) & (m.index.month == 1)].iloc[0]
            jan.append(float(j.iloc[0]))
            rest.append(float((e.iloc[0] / jan_end - 1) * 100))
    jan, rest = np.array(jan), np.array(rest)
    sims = [np.corrcoef(jan, RNG.permutation(rest))[0, 1] for _ in range(5000)]
    c = float(np.corrcoef(jan, rest)[0, 1])
    agree = float(np.mean(np.sign(jan) == np.sign(rest)))
    out["january_barometer"] = {"years": len(jan), "corr": round(c, 2), "p": round(float(np.mean(np.abs(sims) >= abs(c))), 3),
                                "same_direction_share": round(agree, 2),
                                "rest_after_up_jan": round(float(rest[jan > 0].mean()), 1), "rest_after_down_jan": round(float(rest[jan <= 0].mean()), 1),
                                "pairs": [[round(a, 1), round(b, 1)] for a, b in zip(jan, rest)]}

    # Fiscal years (April–March).
    fy = px.resample("YE-MAR").last().pct_change().dropna() * 100
    out["fiscal_years"] = {f"FY{str(d.year)[2:]}": round(float(v), 1) for d, v in fy.items() if d.year >= 1992}

    # Election cycle: year 0 = Lok Sabha result year (5-year terms, some cut short).
    pos_ = {}
    for yv in yr.index:
        last = max(e for e in ELECTION_YEARS if e <= yv) if yv >= ELECTION_YEARS[0] else None
        if last is not None:
            pos_[yv] = min(yv - last, 4)
    lab = np.array([pos_[yv] for yv in yr.index])
    vals = yr.values
    def spread(v, l):
        return sum((l == g).sum() * (v[l == g].mean() - v.mean()) ** 2 for g in np.unique(l))
    obs = spread(vals, lab)
    sims = [spread(vals, RNG.permutation(lab)) for _ in range(5000)]
    out["election_cycle"] = {"means": {int(g): round(float(vals[lab == g].mean()), 1) for g in np.unique(lab)},
                             "counts": {int(g): int((lab == g).sum()) for g in np.unique(lab)},
                             "p": round(float(np.mean(np.array(sims) >= obs)), 3)}

    # Decade pattern (year ending 0–9).
    dig = np.array([v % 10 for v in yr.index])
    obs = spread(vals, dig)
    sims = [spread(vals, RNG.permutation(dig)) for _ in range(5000)]
    out["decennial"] = {"means": {int(g): round(float(vals[dig == g].mean()), 1) for g in range(10)},
                        "counts": {int(g): int((dig == g).sum()) for g in range(10)},
                        "p": round(float(np.mean(np.array(sims) >= obs)), 3)}

    # Year-over-year: does a big year tend to be followed by a weak one?
    a = float(np.corrcoef(vals[:-1], vals[1:])[0, 1])
    sims = [np.corrcoef(RNG.permutation(vals)[:-1], RNG.permutation(vals)[1:])[0, 1] for _ in range(5000)]
    out["year_after_year"] = {"corr": round(a, 2), "p": round(float(np.mean(np.abs(sims) >= abs(a))), 3),
                              "after_top_third": round(float(vals[1:][vals[:-1] >= np.percentile(vals, 67)].mean()), 1),
                              "after_bottom_third": round(float(vals[1:][vals[:-1] <= np.percentile(vals, 33)].mean()), 1)}

    # Average path through the year (seasonal chart): mean cumulative return by trading day of year.
    r = np.log(px).diff().dropna() * 100
    tdy = r.groupby(r.index.year).cumcount() + 1
    seas = {}
    eras = eras or {"1991–2007": ("1991-01-01", "2007-12-31"), "2008–2026": ("2008-01-01", "2026-12-31"), "All years": ("1991-01-01", "2026-12-31")}
    for h, (a_, b_) in eras.items():
        m_ = (r.index >= a_) & (r.index <= b_) & (tdy <= 250)
        prof = r[m_].groupby(tdy[m_]).mean().cumsum()
        seas[h] = [round(float(x), 3) for x in prof.values]
    out["seasonal_path"] = seas

    # Month x year heatmap.
    hm = mr[mr.index.year >= 1991]
    out["heatmap"] = {"years": sorted(set(int(x) for x in hm.index.year)),
                      "values": [[(round(float(hm[(hm.index.year == yv) & (hm.index.month == mo)].iloc[0]), 1)
                                   if len(hm[(hm.index.year == yv) & (hm.index.month == mo)]) else None) for mo in range(1, 13)]
                                 for yv in sorted(set(hm.index.year))]}
    # Month-of-year hit rates.
    out["month_stats"] = {int(mo): {"mean": round(float(hm[hm.index.month == mo].mean()), 2), "median": round(float(hm[hm.index.month == mo].median()), 2),
                                    "up_share": round(float((hm[hm.index.month == mo] > 0).mean()), 2), "n": int((hm.index.month == mo).sum())}
                          for mo in range(1, 13)}
    return out


def main():
    px, r = load()
    res = {"data": [f"{r.index[0]:%Y-%m-%d}", f"{r.index[-1]:%Y-%m-%d}", int(len(r))]}
    sh = shapes(r)
    adj_r = holm([t["returns"]["p"] for _, t in sh])
    adj_v = holm([t["volatility"]["p"] for _, t in sh])
    for (_, t), a, b in zip(sh, adj_r, adj_v):
        t["returns"]["p_adj"], t["volatility"]["p_adj"] = round(float(a), 4), round(float(b), 4)
    res["shapes"] = {k: t for k, t in sh}
    res["events"], res["expiry_info"] = events(r, px)
    res["yearly"] = yearly(px)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "calendar.json").write_text(json.dumps(res, indent=1))
    # Summary
    for k, t in res["shapes"].items():
        print(f"SHAPE {k:8s} {t['name']:38s} returns p {t['returns']['p']:.4f} adj {t['returns']['p_adj']:.3f} | vol p {t['volatility']['p']:.4f} adj {t['volatility']['p_adj']:.3f}")
    for k, rows in res["events"].items():
        for t in rows:
            rr, vv = t["returns"], t["volatility"]
            extra = f"in {rr['in']:+.3f} out {rr['out']:+.3f}" if t["kind"] == "diff" else ""
            print(f"EVENT {k:8s} {t['name']:48s} ret p {rr['p']:.4f} adj {rr['p_adj']:.3f} {extra} | vol p {vv['p']:.4f} adj {vv['p_adj']:.3f}"
                  + (f" vol in {vv['in']:.3f} out {vv['out']:.3f}" if t["kind"] == "diff" else "")
                  + "  halves(ret): " + ", ".join(f"{h} {rr[h]['p']:.3f}" for h in HALVES if h in rr)
                  + "  halves(vol): " + ", ".join(f"{h} {vv[h]['p']:.3f}" for h in HALVES if h in vv))
    y = res["yearly"]
    print({k: y[k] for k in ("january_barometer", "election_cycle", "decennial", "year_after_year")} | {"jb_pairs": None})
    print(res["expiry_info"])


if __name__ == "__main__":
    main()
