"""Nifty 50 through a broad lens: how weeks, months, quarters, half-years and years relate to each other.

  1. Correlograms        correlation of each period with the one 1…k periods later (weeks to 52, months to 24,
                         quarters to 12, years to 5), including "same month / quarter last year"
  2. Lookback × horizon  correlation of the last L months' return with the next H months' return
                         (L = 1…60, H = 1…36): where trends persist and where they reverse
  3. Co-movement         which calendar months (and quarters) move together within a year; H1 vs H2
  4. After a run         next 1 and 3 years by how the last 1 and 3 years went
  5. Holding odds        share of start dates with a gain, and typical / worst / best result, holding 1 month to 10 years
  6. Stability           rolling 10-year view of the main relationships

Nulls: returns are shuffled (2,000 times) and every statistic is recomputed on the shuffled series exactly as on the
real one, so the overlap between windows is built into the null. Correlograms and the month matrix use a family-wise
"largest of all" null so the many lags/pairs are corrected together. Every result is also computed for 1990–2007
and 2008–2026.

    .venv/bin/python research/broad_lens.py   -> research/out/broad_lens.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "out"
RNG = np.random.default_rng(31)
N = 2000
ERAS = {"1990–2007": ("1990-01-01", "2007-12-31"), "2008–2026": ("2008-01-01", "2026-12-31")}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load():
    c = pd.read_csv(ROOT / "data" / "nse" / "nifty50_close_daily.csv", index_col=0, parse_dates=True)["close"]
    return c


def complete(close, rule):
    """Log % returns of complete periods (unfinished first and last periods dropped)."""
    last = close.resample(rule).last().dropna()
    r = (np.log(last).diff() * 100).dropna()
    ends = close.groupby(pd.Grouper(freq=rule)).apply(lambda s: s.index.max()).dropna()
    if (r.index[-1] - pd.Timestamp(ends.iloc[-1])).days > 3:
        r = r.iloc[:-1]
    return r.iloc[1:]


def acf(x, k):
    x = np.asarray(x, float) - np.mean(x)
    d = (x ** 2).sum()
    return np.array([(x[j:] * x[:-j]).sum() / d for j in range(1, k + 1)])


# ------------------------------------------------------------ 1. correlograms

def correlogram(x, k):
    obs = acf(x.values, k)
    sims = np.array([acf(RNG.permutation(x.values), k) for _ in range(N)])
    p_point = ((np.abs(sims) >= np.abs(obs)).sum(axis=0) + 1) / (N + 1)
    mx = np.abs(sims).max(axis=1)
    p_family = np.array([(np.sum(mx >= abs(o)) + 1) / (N + 1) for o in obs])
    band = np.percentile(np.abs(sims), 95, axis=0)
    eras = {}
    for h, (a, b) in ERAS.items():
        xe = x[(x.index >= a) & (x.index <= b)].values
        eras[h] = acf(xe, k).round(3).tolist() if len(xe) > 3 * k else None
    return {"lags": list(range(1, k + 1)), "acf": obs.round(4).tolist(), "band95": band.round(4).tolist(),
            "p_point": p_point.round(4).tolist(), "p_family": p_family.round(4).tolist(), "eras": eras, "n": int(len(x))}


# ------------------------------------------------------------ 2. lookback x horizon

LOOK = [1, 3, 6, 12, 24, 36, 60]
HOR = [1, 3, 6, 12, 24, 36]


def grid_stats(r):
    """corr(trailing L-month sum, next H-month sum) for all L, H on a monthly series r (numpy)."""
    cs = np.concatenate([[0.0], np.cumsum(r)])
    T = len(r)
    out = np.full((len(LOOK), len(HOR)), np.nan)
    for i, L in enumerate(LOOK):
        for j, H in enumerate(HOR):
            t = np.arange(L, T - H + 1)  # split point: past = r[t-L:t], future = r[t:t+H]
            if len(t) < 24:
                continue
            past = cs[t] - cs[t - L]
            fut = cs[t + H] - cs[t]
            out[i, j] = np.corrcoef(past, fut)[0, 1]
    return out


def lookback_horizon(m):
    r = m.values
    obs = grid_stats(r)
    sims = np.array([grid_stats(RNG.permutation(r)) for _ in range(N)])
    p = (np.sum(np.abs(sims) >= np.abs(obs)[None], axis=0) + 1) / (N + 1)
    mean_null = np.nanmean(sims, axis=0)
    eras = {}
    for h, (a, b) in ERAS.items():
        me = m[(m.index >= a) & (m.index <= b)].values
        eras[h] = np.round(grid_stats(me), 3).tolist()
    flat = p[np.isfinite(p)]
    order = np.argsort(flat)
    adj = np.empty_like(flat)
    run = 0.0
    for rank, idx in enumerate(order):
        run = max(run, min(1.0, (len(flat) - rank) * flat[idx]))
        adj[idx] = run
    padj = np.full(p.shape, np.nan)
    padj[np.isfinite(p)] = adj
    # Independent periods for each cell, a reminder of how little data the long cells rest on.
    T = len(r)
    nind = [[round((T - L - H + 1) / max(L, H), 1) for H in HOR] for L in LOOK]
    # One combined test of the long-horizon corner (lookback >= 12 months, horizon >= 12 months): the average correlation
    # there, minus what shuffled data gives (overlapping windows bias correlations down even with no pattern).
    li = [i for i, L in enumerate(LOOK) if L >= 12]
    hj = [j for j, H in enumerate(HOR) if H >= 12]
    corner = lambda g: float(np.nanmean(g[np.ix_(li, hj)]))
    c_obs = corner(obs)
    c_sims = np.array([corner(s) for s in sims])
    c_excess = c_obs - c_sims.mean()
    c_p = float((np.sum(np.abs(c_sims - c_sims.mean()) >= abs(c_excess)) + 1) / (N + 1))
    corner_eras = {}
    for h, (a, b) in ERAS.items():
        me = m[(m.index >= a) & (m.index <= b)].values
        ge = grid_stats(me)
        se = np.array([corner(grid_stats(RNG.permutation(me))) for _ in range(500)])
        corner_eras[h] = {"corr": round(corner(ge), 3), "null": round(float(se.mean()), 3), "excess": round(corner(ge) - float(se.mean()), 3),
                          "p": round(float((np.sum(np.abs(se - se.mean()) >= abs(corner(ge) - se.mean())) + 1) / 501), 4)}
    corner_res = {"corr": round(c_obs, 3), "null": round(float(c_sims.mean()), 3), "excess": round(c_excess, 3), "p": round(c_p, 4), "eras": corner_eras}
    return {"look": LOOK, "hor": HOR, "corr": np.round(obs, 3).tolist(), "null_mean": np.round(mean_null, 3).tolist(), "corner": corner_res,
            "p": np.round(p, 4).tolist(), "p_adj": np.round(padj, 4).tolist(), "eras": eras, "independent": nind}


# ------------------------------------------------------------ 3. co-movement

def month_matrix(m):
    df = pd.DataFrame({"y": m.index.year, "mo": m.index.month, "r": m.values}).pivot(index="y", columns="mo", values="r").dropna()
    X = df.values
    C = np.corrcoef(X.T)
    iu = np.triu_indices(12, 1)
    obs = C[iu]
    sims = []
    for _ in range(N):
        Xs = np.column_stack([RNG.permutation(X[:, j]) for j in range(12)])
        sims.append(np.corrcoef(Xs.T)[iu])
    sims = np.array(sims)
    mx = np.abs(sims).max(axis=1)
    p_family = np.array([(np.sum(mx >= abs(o)) + 1) / (N + 1) for o in obs])
    p_point = ((np.abs(sims) >= np.abs(obs)).sum(axis=0) + 1) / (N + 1)
    pairs = sorted([{"a": MONTHS[i], "b": MONTHS[j], "corr": round(float(C[i, j]), 3), "p": round(float(pp), 4), "p_family": round(float(pf), 4)}
                    for (i, j), pp, pf in zip(zip(*iu), p_point, p_family)], key=lambda d: d["p"])
    return {"years": [int(df.index[0]), int(df.index[-1])], "n_years": int(len(df)), "matrix": np.round(C, 3).tolist(), "pairs": pairs}


def quarter_matrix(q):
    df = pd.DataFrame({"y": q.index.year, "q": q.index.quarter, "r": q.values}).pivot(index="y", columns="q", values="r").dropna()
    X = df.values
    C = np.corrcoef(X.T)
    iu = np.triu_indices(4, 1)
    obs = C[iu]
    sims = np.array([np.corrcoef(np.column_stack([RNG.permutation(X[:, j]) for j in range(4)]).T)[iu] for _ in range(N)])
    mx = np.abs(sims).max(axis=1)
    p_family = [(np.sum(mx >= abs(o)) + 1) / (N + 1) for o in obs]
    pairs = [{"a": f"Q{i + 1}", "b": f"Q{j + 1}", "corr": round(float(C[i, j]), 3), "p_family": round(float(pf), 4)} for (i, j), pf in zip(zip(*iu), p_family)]
    return {"n_years": int(len(df)), "matrix": np.round(C, 3).tolist(), "pairs": pairs}


def halves(close):
    h = complete(close, "2QE-DEC") if False else None  # placeholder for clarity
    y = close.resample("YE").last()
    mid = close.resample("QE").last()
    rows = []
    for yr in range(close.index[0].year + 1, close.index[-1].year):
        try:
            p0 = y[str(yr - 1)].iloc[0]
            p6 = mid[f"{yr}-06"].iloc[0]
            p12 = y[str(yr)].iloc[0]
        except (KeyError, IndexError):
            continue
        rows.append((yr, np.log(p6 / p0) * 100, np.log(p12 / p6) * 100))
    df = pd.DataFrame(rows, columns=["y", "h1", "h2"]).set_index("y")
    obs = float(np.corrcoef(df.h1, df.h2)[0, 1])
    sims = np.array([np.corrcoef(RNG.permutation(df.h1.values), df.h2.values)[0, 1] for _ in range(N)])
    # H2 -> next year's H1
    nxt = df.h1.shift(-1)
    m = nxt.notna()
    obs2 = float(np.corrcoef(df.h2[m], nxt[m])[0, 1])
    sims2 = np.array([np.corrcoef(RNG.permutation(df.h2[m].values), nxt[m].values)[0, 1] for _ in range(N)])
    return {"years": int(len(df)), "h1_h2": {"corr": round(obs, 3), "p": round(float((np.sum(np.abs(sims) >= abs(obs)) + 1) / (N + 1)), 4),
                                             "h2_after_up_h1": round(float(df.h2[df.h1 > 0].mean()), 1), "h2_after_down_h1": round(float(df.h2[df.h1 <= 0].mean()), 1)},
            "h2_next_h1": {"corr": round(obs2, 3), "p": round(float((np.sum(np.abs(sims2) >= abs(obs2)) + 1) / (N + 1)), 4)},
            "pairs": [[int(i), round(float(a), 1), round(float(b), 1)] for i, a, b in df.itertuples()]}


# ------------------------------------------------------------ 4. after a run

def after_run(m, look, fwd, nb=5):
    cs = np.concatenate([[0.0], np.cumsum(m.values)])
    T = len(m)
    t = np.arange(look, T - fwd + 1)
    past = cs[t] - cs[t - look]
    fut = cs[t + fwd] - cs[t]
    q = pd.qcut(past, nb, labels=False)
    rows = []
    for b in range(nb):
        sel = q == b
        rows.append({"bucket": b + 1, "past_range": [round(float(past[sel].min()), 1), round(float(past[sel].max()), 1)],
                     "fwd_mean_ann": round(float(fut[sel].mean() * 12 / fwd), 1), "fwd_up_share": round(float((fut[sel] > 0).mean()), 2),
                     "fwd_worst": round(float(fut[sel].min()), 1), "n": int(sel.sum())})
    spread = rows[-1]["fwd_mean_ann"] - rows[0]["fwd_mean_ann"]

    def stat(rr):
        c2 = np.concatenate([[0.0], np.cumsum(rr)])
        pa = c2[t] - c2[t - look]
        fu = c2[t + fwd] - c2[t]
        qq = pd.qcut(pa, nb, labels=False)
        return (fu[qq == nb - 1].mean() - fu[qq == 0].mean()) * 12 / fwd
    sims = np.array([stat(RNG.permutation(m.values)) for _ in range(N)])
    p = float((np.sum(np.abs(sims) >= abs(spread)) + 1) / (N + 1))
    eras = {}
    for h, (a, b) in ERAS.items():
        me = m[(m.index >= a) & (m.index <= b)]
        if len(me) < look + fwd + 5 * nb:
            continue
        c2 = np.concatenate([[0.0], np.cumsum(me.values)])
        t2 = np.arange(look, len(me) - fwd + 1)
        pa, fu = c2[t2] - c2[t2 - look], c2[t2 + fwd] - c2[t2]
        qq = pd.qcut(pa, nb, labels=False)
        eras[h] = {"bottom_fwd_ann": round(float(fu[qq == 0].mean() * 12 / fwd), 1), "top_fwd_ann": round(float(fu[qq == nb - 1].mean() * 12 / fwd), 1),
                   "spread": round(float((fu[qq == nb - 1].mean() - fu[qq == 0].mean()) * 12 / fwd), 1)}
    now_past = float(cs[-1] - cs[-1 - look])
    now_bucket = int(np.searchsorted(np.sort([r["past_range"][1] for r in rows])[:-1], now_past) + 1)
    return {"look": look, "fwd": fwd, "rows": rows, "top_minus_bottom_ann": round(spread, 1), "p": round(p, 4), "eras": eras,
            "independent_periods": round(len(t) / max(look, fwd), 1), "now_past": round(now_past, 1), "now_bucket": now_bucket}


# ------------------------------------------------------------ 5. holding odds

def holding(close):
    m = np.log(close.resample("ME").last())
    m = m.iloc[1:-1]  # complete months only
    out = []
    for H, lab in ((1, "1 month"), (3, "3 months"), (6, "6 months"), (12, "1 year"), (24, "2 years"), (36, "3 years"),
                   (60, "5 years"), (84, "7 years"), (120, "10 years")):
        g = (m.shift(-H) - m).dropna() * 100
        ann = (np.exp(g / 100) ** (12 / H) - 1) * 100
        out.append({"h": H, "label": lab, "n_starts": int(len(g)), "independent": round(len(g) / H, 1), "up_share": round(float((g > 0).mean()), 3),
                    "median_ann": round(float(ann.median()), 1), "worst_total": round(float((np.exp(g.min() / 100) - 1) * 100), 1),
                    "best_total": round(float((np.exp(g.max() / 100) - 1) * 100), 1),
                    "worst_start": f"{g.idxmin():%b %Y}", "p10_ann": round(float(np.percentile(ann, 10)), 1), "p90_ann": round(float(np.percentile(ann, 90)), 1)})
    return out


# ------------------------------------------------------------ 6. stability

def rolling(m, q):
    win = 120
    rows = []
    for i in range(win, len(m) + 1, 3):
        seg = m.iloc[i - win:i].values
        cs = np.concatenate([[0.0], np.cumsum(seg)])
        t = np.arange(12, len(seg) - 12 + 1)
        c12 = np.corrcoef(cs[t] - cs[t - 12], cs[t + 12] - cs[t])[0, 1]
        rows.append({"end": f"{m.index[i - 1]:%Y-%m}", "lag1_month": round(float(acf(seg, 1)[0]), 3), "12m_vs_next_12m": round(float(c12), 3)})
    return rows


def summarize(res):
    """Plain list of what passes, for the dashboard header."""
    finds = []
    for scale, c in res["correlograms"].items():
        for lag, a, pf, pp in zip(c["lags"], c["acf"], c["p_family"], c["p_point"]):
            if pf < 0.05:
                er = [c["eras"][h][lag - 1] if c["eras"][h] else None for h in ERAS]
                same = all(e is not None and np.sign(e) == np.sign(a) for e in er)
                finds.append({"kind": "correlogram", "scale": scale, "lag": lag, "value": a, "p_family": pf, "both_eras": bool(same)})
    g = res["lookback_horizon"]
    for i, L in enumerate(g["look"]):
        for j, H in enumerate(g["hor"]):
            pa = g["p_adj"][i][j]
            if pa is not None and np.isfinite(pa) and pa < 0.05:
                er = [g["eras"][h][i][j] for h in ERAS]
                same = all(e is not None and np.isfinite(e) and np.sign(e) == np.sign(g["corr"][i][j]) for e in er)
                finds.append({"kind": "grid", "look": L, "hor": H, "value": g["corr"][i][j], "p_adj": pa, "both_eras": bool(same)})
    for p in res["month_matrix"]["pairs"]:
        if p["p_family"] < 0.05:
            finds.append({"kind": "months", "pair": f"{p['a']}–{p['b']}", "value": p["corr"], "p_family": p["p_family"]})
    for k in ("after_1y", "after_3y"):
        a = res[k]
        if a["p"] < 0.05:
            finds.append({"kind": k, "value": a["top_minus_bottom_ann"], "p": a["p"]})
    return finds


def main():
    close = load()
    w, m, q, y = complete(close, "W-FRI"), complete(close, "ME"), complete(close, "QE"), complete(close, "YE")
    res = {"data": [f"{close.index[0]:%Y-%m-%d}", f"{close.index[-1]:%Y-%m-%d}"],
           "counts": {"weeks": len(w), "months": len(m), "quarters": len(q), "years": len(y)}}
    print("correlograms…", flush=True)
    res["correlograms"] = {"week": correlogram(w, 52), "month": correlogram(m, 24), "quarter": correlogram(q, 12), "year": correlogram(y, 5)}
    print("lookback × horizon…", flush=True)
    res["lookback_horizon"] = lookback_horizon(m)
    print("co-movement…", flush=True)
    res["month_matrix"] = month_matrix(m)
    res["quarter_matrix"] = quarter_matrix(q)
    res["halves"] = halves(close)
    print("after a run…", flush=True)
    res["after_1y"] = after_run(m, 12, 12)
    res["after_3y"] = after_run(m, 36, 36)
    res["holding"] = holding(close)
    res["rolling"] = rolling(m, q)
    res["passes"] = summarize(res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "broad_lens.json").write_text(json.dumps(res, default=lambda o: None if isinstance(o, float) and not np.isfinite(o) else o).replace("NaN", "null"))
    # Console summary
    for s, c in res["correlograms"].items():
        top = sorted(zip(c["lags"], c["acf"], c["p_point"], c["p_family"]), key=lambda t: t[2])[:3]
        print(f"ACF {s:8s} n={c['n']:5d} strongest lags: " + "; ".join(f"lag {l} {a:+.3f} p {pp:.3f} fam {pf:.3f}" for l, a, pp, pf in top))
    g = res["lookback_horizon"]
    print("GRID corr (rows = lookback months, cols = horizon months):")
    for L, row, prow, arow in zip(g["look"], g["corr"], g["p"], g["p_adj"]):
        print(f"  L={L:3d} " + " ".join(f"{c:+.2f}({p:.2f}|{a:.2f})" if c == c else "   –   " for c, p, a in zip(row, prow, arow)))
    mm = res["month_matrix"]
    print("MONTH pairs top:", mm["pairs"][:4])
    print("QUARTER pairs:", res["quarter_matrix"]["pairs"])
    print("HALVES:", {k: v for k, v in res["halves"].items() if k != "pairs"})
    for k in ("after_1y", "after_3y"):
        a = res[k]
        print(k, "spread", a["top_minus_bottom_ann"], "p", a["p"], "indep", a["independent_periods"], [(r["bucket"], r["past_range"], r["fwd_mean_ann"], r["fwd_up_share"]) for r in a["rows"]], "now", a["now_past"], a["now_bucket"])
    for h in res["holding"]:
        print("HOLD", h)
    print("PASSES:", res["passes"])


if __name__ == "__main__":
    main()
