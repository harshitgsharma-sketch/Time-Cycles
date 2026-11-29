"""Period-to-period patterns: treat each week, month, quarter and year as one bar (close at the end of the
period vs close at the end of the previous one) and look for patterns between bars.

For every asset (Nifty 50 and five stocks) and every period length:
  follow-through   does this period's direction carry into the next? (lag-1 correlation; next return after up vs down)
  streaks          what follows 3 (2 for quarters) periods in the same direction?
  big moves        what follows the biggest 10% of up and down periods?
  trend            does the sign of the last ~quarter / ~year predict the next period?
  build-up         variance ratio: do returns add up faster (momentum) or slower (mean reversion) than a random walk?
  runs             are up/down sequences streakier or choppier than coin flips?
  position         does the period's place in the year (week of month, month of year, quarter of year) matter?
  barometer        does the first part of a period predict the rest?

Nulls:
  predictive tests  the signal series is circularly shifted against the outcome (both keep their own clustering)
  position tests    the return series is block-shuffled (half-year blocks) under fixed calendar labels
  variance ratio    Lo–MacKinlay z statistic robust to changing volatility
  runs              Wald–Wolfowitz runs test
Holm correction within each asset × period; every test is repeated in each half of the asset's history.

    .venv/bin/python research/period_patterns.py   -> research/out/period_patterns.json
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from cycles.stats import holm  # noqa: E402

RNG = np.random.default_rng(23)
N = 2000
OUT = ROOT / "research" / "out"
PERIODS = {
    "week": {"rule": "W-FRI", "label": "week", "big": 0.10, "streak": 3, "trends": [(13, "last 13 weeks (a quarter)"), (52, "last 52 weeks (a year)")],
             "vr": [(4, "a month"), (13, "a quarter"), (52, "a year")], "block": 13, "min_shift": 26},
    "month": {"rule": "ME", "label": "month", "big": 0.10, "streak": 3, "trends": [(3, "last 3 months"), (12, "last 12 months")],
              "vr": [(3, "a quarter"), (6, "half a year"), (12, "a year")], "block": 6, "min_shift": 12},
    "quarter": {"rule": "QE", "label": "quarter", "big": 0.15, "streak": 2, "trends": [(4, "last 4 quarters")],
                "vr": [(2, "half a year"), (4, "a year")], "block": 2, "min_shift": 4},
    "year": {"rule": "YE", "label": "year", "big": 0.20, "streak": 2, "trends": [], "vr": [(2, "two years"), (3, "three years")], "block": 1, "min_shift": 2},
}


# --------------------------------------------------------------- series

def period_returns(close, rule):
    """Log % return per complete period (end close vs previous end close)."""
    last = close.resample(rule).last().dropna()
    ends = close.groupby(pd.Grouper(freq=rule)).apply(lambda s: s.index.max()).dropna()
    r = (np.log(last).diff() * 100).dropna()
    # Drop an unfinished final period: its last trading day must be within 3 days of the calendar period end.
    if len(r) and (r.index[-1] - pd.Timestamp(ends.iloc[-1])).days > 3:
        r = r.iloc[:-1]
    return r


# --------------------------------------------------------------- nulls

def shift_p(sig, out, stat, min_shift, n=N):
    sig, out = np.asarray(sig), np.asarray(out, float)
    obs = stat(sig, out)
    L = len(out)
    if L < 2 * min_shift + 2 or not np.isfinite(obs):
        return obs, float("nan")
    # With short series there are only a few distinct shifts: use each exactly once, so the p-value
    # can never be smaller than 1 / (number of shifts).
    ks = np.arange(min_shift, L - min_shift + 1) if L - 2 * min_shift + 1 <= n else RNG.integers(min_shift, L - min_shift, size=n)
    sims = np.array([stat(np.roll(sig, k), out) for k in ks])
    sims = sims[np.isfinite(sims)]
    return obs, float((np.sum(np.abs(sims) >= abs(obs)) + 1) / (len(sims) + 1))


def block_p(vals, labels, stat, block, n=N):
    v, lab = np.asarray(vals, float), np.asarray(labels)
    obs = stat(v, lab)
    bl = [np.arange(s, min(s + block, len(v))) for s in range(0, len(v), block)]
    sims = np.empty(n)
    for i in range(n):
        o = RNG.permutation(len(bl))
        sims[i] = stat(v[np.concatenate([bl[j] for j in o])], lab)
    return obs, float((np.sum(np.abs(sims) >= abs(obs)) + 1) / (n + 1))


def corr_stat(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 5 or np.std(x[m]) == 0:
        return float("nan")
    return float(np.corrcoef(x[m], y[m])[0, 1])


def diff_stat(sig, y):
    a, b = y[sig == 1], y[sig == 0]
    return float(a.mean() - b.mean()) if len(a) >= 3 and len(b) >= 3 else float("nan")


def spread_stat(v, lab):
    m = v.mean()
    return float(sum((lab == g).sum() * (v[lab == g].mean() - m) ** 2 for g in np.unique(lab)))


def variance_ratio(x, q):
    """Lo–MacKinlay variance ratio with the heteroskedasticity-robust z statistic."""
    x = np.asarray(x, float)
    n = len(x)
    mu = x.mean()
    d = x - mu
    s1 = (d ** 2).sum() / (n - 1)
    sq = np.convolve(x, np.ones(q), "valid") - q * mu
    m = q * (n - q + 1) * (1 - q / n)
    sqv = (sq ** 2).sum() / m
    vr = sqv / s1
    theta = 0.0
    den = (d ** 2).sum() ** 2
    for j in range(1, q):
        delta = n * ((d[j:] ** 2) * (d[:-j] ** 2)).sum() / den
        theta += (2 * (q - j) / q) ** 2 * delta
    z = (vr - 1) / math.sqrt(theta) if theta > 0 else float("nan")
    p = math.erfc(abs(z) / math.sqrt(2)) if np.isfinite(z) else float("nan")
    return float(vr), float(z), float(p)


def runs_test(x):
    s = np.sign(np.asarray(x))
    s = s[s != 0]
    n1, n2 = (s > 0).sum(), (s < 0).sum()
    runs = 1 + (s[1:] != s[:-1]).sum()
    n = n1 + n2
    mu = 2 * n1 * n2 / n + 1
    var = 2 * n1 * n2 * (2 * n1 * n2 - n) / (n ** 2 * (n - 1))
    z = (runs - mu) / math.sqrt(var)
    return int(runs), float(mu), float(z), float(math.erfc(abs(z) / math.sqrt(2)))


# --------------------------------------------------------------- tests

def tests_for(x, close, P, eras):
    """All tests for one period series x (log % returns indexed by period end)."""
    lab = P["label"]
    prev = x.shift(1)
    T = []

    def pred(name, kind, sig, out, desc, extra=None, chart=None):
        sig, out = pd.Series(sig, index=x.index), pd.Series(out, index=x.index)
        m = sig.notna() & out.notna()
        s, o = sig[m].values, out[m].values
        stat = corr_stat if kind == "corr" else diff_stat
        if kind == "diff":
            s = s.astype(int)
        obs, p = shift_p(s, o, stat, P["min_shift"])
        row = {"name": name, "group": desc, "kind": kind, "value": obs, "p": p, "n": int(m.sum())}
        if kind == "diff":
            row["in"], row["out"] = float(o[s == 1].mean()), float(o[s == 0].mean())
            row["n_in"] = int((s == 1).sum())
            row["up_in"], row["up_out"] = float((o[s == 1] > 0).mean()), float((o[s == 0] > 0).mean())
        for h, (a, b) in eras.items():
            mm = m & (x.index >= a) & (x.index <= b)
            ss, oo = sig[mm].values, out[mm].values
            if kind == "diff":
                ss = ss.astype(int)
            ob, ph = shift_p(ss, oo, stat, max(2, P["min_shift"] // 2), n=1000) if mm.sum() >= 12 else (float("nan"), float("nan"))
            row[h] = {"value": ob, "p": ph}
        if extra:
            row.update(extra)
        if chart:
            row["chart"] = chart
        T.append(row)

    # Follow-through.
    pred(f"Follow-through: one {lab} to the next", "corr", prev, x, "follow-through",
         chart={"type": "scatter", "x": prev.values.tolist(), "y": x.values.tolist()})
    up = (prev > 0).astype(float).where(prev.notna())
    pred(f"After an up {lab} vs after a down {lab}", "diff", up, x, "follow-through")
    # Streaks.
    k = P["streak"]
    ups = pd.concat([(x.shift(i) > 0) for i in range(1, k + 1)], axis=1).all(axis=1)
    downs = pd.concat([(x.shift(i) < 0) for i in range(1, k + 1)], axis=1).all(axis=1)
    valid = x.shift(k).notna()
    pred(f"After {k} up {lab}s in a row", "diff", ups.astype(float).where(valid), x, "streaks")
    pred(f"After {k} down {lab}s in a row", "diff", downs.astype(float).where(valid), x, "streaks")
    # Big moves.
    hi, lo = prev.quantile(1 - P["big"]), prev.quantile(P["big"])
    pred(f"After the biggest {int(P['big'] * 100)}% of up {lab}s", "diff", (prev >= hi).astype(float).where(prev.notna()), x, "big moves")
    pred(f"After the biggest {int(P['big'] * 100)}% of down {lab}s", "diff", (prev <= lo).astype(float).where(prev.notna()), x, "big moves")
    # Trend.
    for w, desc in P["trends"]:
        past = x.shift(1).rolling(w).sum()
        pred(f"Trend: {desc} up vs down → next {lab}", "diff", (past > 0).astype(float).where(past.notna()), x, "trend")
    # Build-up (variance ratio).
    for q, desc in P["vr"]:
        if len(x) < 4 * q:
            continue
        vr, z, p = variance_ratio(x.values, q)
        row = {"name": f"Build-up over {desc} ({q} {lab}s)", "group": "build-up", "kind": "vr", "value": vr, "z": z, "p": p, "n": int(len(x)), "q": q}
        for h, (a, b) in eras.items():
            xe = x[(x.index >= a) & (x.index <= b)].values
            row[h] = dict(zip(("value", "z", "p"), variance_ratio(xe, q))) if len(xe) >= 4 * q else {"value": float("nan"), "p": float("nan")}
        T.append(row)
    # Runs.
    runs, mu, z, p = runs_test(x.values)
    row = {"name": f"Streakiness of up and down {lab}s (runs test)", "group": "streaks", "kind": "runs", "value": z, "runs": runs, "expected": mu, "p": p, "n": int(len(x))}
    for h, (a, b) in eras.items():
        xe = x[(x.index >= a) & (x.index <= b)].values
        rr = runs_test(xe) if len(xe) > 10 else (0, 0, float("nan"), float("nan"))
        row[h] = {"value": rr[2], "p": rr[3]}
    T.append(row)
    # Position in the year / month.
    pos = None
    if lab == "week":
        pos, pos_name, names = ((x.index.day - 1) // 7 + 1).values, "Week of the month (by the Friday's date)", [f"Week {i}" for i in range(1, 6)]
    elif lab == "month":
        pos, pos_name, names = x.index.month.values, "Month of the year", ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    elif lab == "quarter":
        pos, pos_name, names = x.index.quarter.values, "Quarter of the year", ["Q1", "Q2", "Q3", "Q4"]
    if pos is not None:
        obs, p = block_p(x.values, pos, spread_stat, P["block"])
        g = pd.Series(x.values, index=pos).groupby(level=0)
        row = {"name": pos_name, "group": "position", "kind": "groups", "value": obs, "p": p, "n": int(len(x)),
               "means": [float(g.mean().get(i, np.nan)) for i in sorted(set(pos))], "se": [float(g.sem().get(i, np.nan)) for i in sorted(set(pos))],
               "up": [float((g.get_group(i) > 0).mean()) for i in sorted(set(pos))], "labels": names[:len(set(pos))]}
        for h, (a, b) in eras.items():
            mm = (x.index >= a) & (x.index <= b)
            row[h] = {"p": block_p(x.values[mm], pos[mm], spread_stat, P["block"], n=1000)[1] if mm.sum() > 20 else float("nan"),
                      "means": [float(pd.Series(x.values[mm], index=pos[mm]).groupby(level=0).mean().get(i, np.nan)) for i in sorted(set(pos))]}
        T.append(row)
    # Barometer: first part of the period vs the rest.
    bar = barometer(close, lab)
    if bar is not None:
        first, rest, desc = bar
        xi = first.index
        obs, p = shift_p(first.values, rest.values, corr_stat, max(2, P["min_shift"]))
        row = {"name": desc, "group": "barometer", "kind": "corr", "value": obs, "p": p, "n": int(len(first)),
               "in": float(rest[first > 0].mean()), "out": float(rest[first <= 0].mean()),
               "same_dir": float((np.sign(first) == np.sign(rest)).mean()),
               "chart": {"type": "scatter", "x": first.values.tolist(), "y": rest.values.tolist()}}
        for h, (a, b) in eras.items():
            mm = (xi >= a) & (xi <= b)
            row[h] = dict(zip(("value", "p"), shift_p(first.values[mm], rest.values[mm], corr_stat, 2, n=1000))) if mm.sum() >= 8 else {"value": float("nan"), "p": float("nan")}
        T.append(row)
    adj = holm([t["p"] if np.isfinite(t["p"]) else 1.0 for t in T])
    for t, a in zip(T, adj):
        t["p_adj"] = float(a)
        t["verdict"] = verdict(t, eras)
    return T


def barometer(close, lab):
    """(first-part return, rest-of-period return, description), both log %, one row per complete period."""
    if lab == "week":
        return None
    if lab == "month":
        sub_rule, n_first, desc = None, 5, "Barometer: first 5 trading days → rest of the month"
    elif lab == "quarter":
        sub_rule, n_first, desc = "ME", 1, "Barometer: first month → rest of the quarter"
    else:
        sub_rule, n_first, desc = "QE", 1, "Barometer: first quarter → rest of the year"
    rule = {"month": "ME", "quarter": "QE", "year": "YE"}[lab]
    lc = np.log(close)
    prev_end = lc.resample(rule).last().shift(1)
    rows = []
    for per_end, grp in lc.groupby(pd.Grouper(freq=rule)):
        if grp.empty or pd.isna(prev_end.get(per_end)):
            continue
        if sub_rule is None:
            if len(grp) < n_first + 5:
                continue
            cut = grp.iloc[n_first - 1]
        else:
            sub = grp.resample(sub_rule).last()
            if len(sub) < 2:
                continue
            cut = sub.iloc[0]
        rows.append((per_end, (cut - prev_end[per_end]) * 100, (grp.iloc[-1] - cut) * 100))
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=["d", "f", "r"]).set_index("d")
    # drop unfinished last period
    last_day = close.index[-1]
    if (df.index[-1] - last_day).days > 3:
        df = df.iloc[:-1]
    df = df.iloc[1:]  # first period may be partial
    return df["f"], df["r"], desc


def verdict(t, eras):
    p, a = t["p"], t["p_adj"]
    if not np.isfinite(p):
        return "no"
    hv = [t.get(h, {}) for h in eras]
    hp = [x.get("p", float("nan")) for x in hv]
    ok = all(np.isfinite(x) and x < 0.10 for x in hp)
    if t["kind"] in ("corr", "diff", "runs"):
        sg = [np.sign(x.get("value", np.nan)) for x in hv]
        ok = ok and sg[0] == sg[1] == np.sign(t["value"])
    elif t["kind"] == "vr":
        sg = [np.sign(x.get("value", np.nan) - 1) for x in hv]
        ok = ok and sg[0] == sg[1] == np.sign(t["value"] - 1)
    if a < 0.05 and ok:
        return "holds"
    if a < 0.05:
        return "era"
    if p < 0.10:
        return "hint"
    return "no"


# --------------------------------------------------------------- assets

def assets():
    nifty = pd.read_csv(ROOT / "data" / "nse" / "nifty50_close_daily.csv", index_col=0, parse_dates=True)["close"]
    yield "NIFTY", "Nifty 50", nifty, {"1990–2007": ("1990-01-01", "2007-12-31"), "2008–2026": ("2008-01-01", "2026-12-31")}
    from stock_calendar import load_stock, eras_for
    from fetch_stocks import STOCKS
    for sym, name in STOCKS.items():
        c, r, d, notes = load_stock(sym)
        # Rebuild a clean close series from the cleaned daily returns (stale and artefact days removed).
        clean = np.exp(r.cumsum() / 100) * c.iloc[0]
        yield sym, name, clean, eras_for(r)


def main():
    out = {}
    for aid, name, close, eras in assets():
        res = {"id": aid, "name": name, "eras": list(eras), "start": f"{close.index[0]:%Y-%m-%d}", "end": f"{close.index[-1]:%Y-%m-%d}", "periods": {}}
        for pk, P in PERIODS.items():
            x = period_returns(close, P["rule"])
            x = x.iloc[1:]  # first period may be partial
            T = tests_for(x, close, P, eras)
            res["periods"][pk] = {"n": int(len(x)), "first": f"{x.index[0]:%Y-%m-%d}", "last": f"{x.index[-1]:%Y-%m-%d}",
                                  "up_share": float((x > 0).mean()), "mean": float(x.mean()), "median": float(x.median()), "sd": float(x.std()),
                                  "best": [f"{x.idxmax():%Y-%m-%d}", float(x.max())], "worst": [f"{x.idxmin():%Y-%m-%d}", float(x.min())],
                                  "series": {"d": [f"{d:%Y-%m-%d}" for d in x.index], "v": [round(float(v), 3) for v in x.values]},
                                  "tests": T}
            hits = [(t["name"], t["verdict"], round(t["p_adj"], 3)) for t in T if t["verdict"] in ("holds", "era")]
            print(f"{name:30s} {pk:8s} n={len(x):5d} up {np.mean(x > 0):.2f}  hits: {hits}")
        out[aid] = res
    OUT.mkdir(parents=True, exist_ok=True)

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (float, np.floating)):
            return None if not np.isfinite(o) else round(float(o), 5)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.bool_):
            return bool(o)
        return o
    (OUT / "period_patterns.json").write_text(json.dumps(clean(out)))


if __name__ == "__main__":
    main()
