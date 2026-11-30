"""Best/worst periods and turnaround timing for the Nifty 50 and five NSE stocks.

A. Best and worst
   - month of the year, week of the year (1–52), quarter of the year: average, median, share up, best/worst
   - persistence: do the same months / weeks lead in both halves of the history? (rank correlation between eras)
   - years: best and worst calendar years; for stocks, how closely their years follow the Nifty's
B. Turnaround timing
   - in which month does each year make its low / its high?
   - in which month of the quarter does each quarter make its low / high?
   - in which part of the month (trading days 1–5, 6–10, 11–15, 16+) does each month make its low / high?
   - in which months do 10% swing lows and highs fall?

Nulls
   - spread between months / weeks / quarters: block shuffle of the period returns (half-year blocks)
   - persistence between eras: one era's labels shuffled
   - timing: 500 simulated price paths built from the asset's own daily moves in 20-day blocks, placed on the real
     calendar. With upward drift a year's low tends to come early and its high late even in pure noise, so timing is
     always compared with these paths, never with an even spread.
Holm correction within each asset.

    .venv/bin/python research/seasons_turns.py   -> research/out/seasons_turns.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from cycles.stats import holm, swings  # noqa: E402
from period_patterns import assets, period_returns  # noqa: E402

RNG = np.random.default_rng(41)
N_SHUF = 2000
N_PATHS = 500
OUT = ROOT / "research" / "out"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# ---------------------------------------------------------------- helpers

def spread(v, lab):
    m = v.mean()
    return float(sum((lab == g).sum() * (v[lab == g].mean() - m) ** 2 for g in np.unique(lab)))


def block_p(v, lab, block, n=N_SHUF):
    v, lab = np.asarray(v, float), np.asarray(lab)
    obs = spread(v, lab)
    bl = [np.arange(s, min(s + block, len(v))) for s in range(0, len(v), block)]
    sims = np.empty(n)
    for i in range(n):
        o = RNG.permutation(len(bl))
        sims[i] = spread(v[np.concatenate([bl[j] for j in o])], lab)
    return float((np.sum(sims >= obs) + 1) / (n + 1))


def spearman(a, b):
    ra, rb = pd.Series(a).rank().values, pd.Series(b).rank().values
    return float(np.corrcoef(ra, rb)[0, 1])


def persistence(x, labels, eras, groups):
    """Rank correlation of group means between the two eras, vs shuffled labels in the second era."""
    means = []
    for a, b in eras.values():
        m = (x.index >= a) & (x.index <= b)
        s = pd.Series(x.values[m], index=labels[m]).groupby(level=0).mean().reindex(groups)
        means.append(s.values)
    if any(np.isnan(mm).sum() > len(groups) // 4 for mm in means):
        return None
    ok = ~(np.isnan(means[0]) | np.isnan(means[1]))
    a, b = means[0][ok], means[1][ok]
    obs = spearman(a, b)
    # null: the second era's period returns keep their values but get shuffled labels
    (a2, b2) = list(eras.values())[1]
    m2 = (x.index >= a2) & (x.index <= b2)
    v2, l2 = x.values[m2], labels[m2]
    sims = []
    for _ in range(N_SHUF):
        sh = pd.Series(v2, index=RNG.permutation(l2)).groupby(level=0).mean().reindex(groups).values
        sims.append(spearman(a, sh[ok]))
    sims = np.array(sims)
    p = float((np.sum(sims >= obs) + 1) / (N_SHUF + 1))  # one-sided: persistence means a positive rank correlation
    return {"rho": round(obs, 3), "p": round(p, 4), "era_means": [np.round(mm, 3).tolist() for mm in means]}


def profile(x, labels, groups, names, eras, block):
    df = pd.DataFrame({"v": x.values, "g": labels})
    g = df.groupby("g")["v"]
    rows = []
    for k, nm in zip(groups, names):
        if k not in g.groups:
            continue
        s = g.get_group(k)
        rows.append({"name": nm, "mean": round(float(s.mean()), 3), "median": round(float(s.median()), 3), "up": round(float((s > 0).mean()), 3),
                     "n": int(len(s)), "se": round(float(s.sem()), 3)})
    p = block_p(x.values, labels, block)
    pers = persistence(x, labels, eras, groups)
    ranked = sorted(rows, key=lambda r: r["mean"])
    return {"rows": rows, "p_spread": round(p, 4), "persistence": pers,
            "best": [r["name"] for r in ranked[::-1][:3]], "worst": [r["name"] for r in ranked[:3]]}


# ---------------------------------------------------------------- timing

def boot_logpaths(close, n):
    lr = np.diff(np.log(close.values))
    L = len(lr)
    block = 20
    nb = int(np.ceil(L / block))
    out = np.empty((n, L + 1))
    for i in range(n):
        st = RNG.integers(0, L - block, size=nb)
        path = np.concatenate([lr[s:s + block] for s in st])[:L]
        out[i] = np.concatenate([[0.0], np.cumsum(path)])
    return out


def extreme_bins(lp, idx, period, binner, nbins):
    """For each complete period, the bin (e.g. month of year) holding the period's lowest and highest close."""
    s = pd.Series(lp, index=idx)
    key = idx.to_period(period)
    grp = s.groupby(key)
    lo, hi = grp.idxmin(), grp.idxmax()
    # complete periods only: drop first and last
    lo, hi = lo.iloc[1:-1], hi.iloc[1:-1]
    return lo, hi


def counts(dates, binner, nbins):
    b = binner(pd.DatetimeIndex(dates.values))
    return np.bincount(b, minlength=nbins)[:nbins]


def month_bin(d):
    return (d.month - 1).values


def month_in_quarter_bin(d):
    return ((d.month - 1) % 3).values


def part_of_month_bin_factory(idx):
    s = pd.Series(range(len(idx)), index=idx)
    pos = s.groupby(idx.to_period("M")).rank(method="first").astype(int)
    pos_map = dict(zip(idx, pos.values))

    def f(d):
        p = np.array([pos_map[x] for x in d])
        return np.select([p <= 5, p <= 10, p <= 15], [0, 1, 2], 3)
    return f


def timing_test(close, paths, eras, period, binner, nbins, names, what):
    idx = close.index
    lp = np.log(close.values)
    lo, hi = extreme_bins(lp, idx, period, binner, nbins)
    res = {"what": what, "names": names}
    for kind, dates in (("low", lo), ("high", hi)):
        obs = counts(dates, binner, nbins)
        sims = []
        for P in paths:
            l2, h2 = extreme_bins(P, idx, period, binner, nbins)
            sims.append(counts(l2 if kind == "low" else h2, binner, nbins))
        sims = np.array(sims)
        exp = sims.mean(axis=0)
        chi = lambda c: float((((c - exp) ** 2) / np.maximum(exp, 0.5)).sum())
        c_obs = chi(obs)
        c_sims = np.array([chi(s) for s in sims])
        p = float((np.sum(c_sims >= c_obs) + 1) / (len(c_sims) + 1))
        # per-bin: share of paths with at least as many as observed
        p_bin = [float((np.sum(sims[:, j] >= obs[j]) + 1) / (len(sims) + 1)) for j in range(nbins)]
        era = {}
        for h, (a, b) in eras.items():
            m = (dates.index.start_time >= a) & (dates.index.start_time <= b)
            eo = counts(dates[m], binner, nbins)
            esims = []
            for P in paths:
                l2, h2 = extreme_bins(P, idx, period, binner, nbins)
                d2 = l2 if kind == "low" else h2
                m2 = (d2.index.start_time >= a) & (d2.index.start_time <= b)
                esims.append(counts(d2[m2], binner, nbins))
            esims = np.array(esims)
            eexp = esims.mean(axis=0)
            echi = lambda c: float((((c - eexp) ** 2) / np.maximum(eexp, 0.5)).sum())
            ec = np.array([echi(s) for s in esims])
            era[h] = {"counts": eo.tolist(), "expected": np.round(eexp, 2).tolist(), "p": round(float((np.sum(ec >= echi(eo)) + 1) / (len(ec) + 1)), 4),
                      "top": names[int(np.argmax(eo - eexp))]}
        top = int(np.argmax(obs - exp))
        res[kind] = {"counts": obs.tolist(), "expected": np.round(exp, 2).tolist(), "p": round(p, 4), "p_bin": [round(x, 4) for x in p_bin],
                     "n": int(obs.sum()), "top": names[top], "top_excess": round(float(obs[top] - exp[top]), 1), "eras": era,
                     "dates": [f"{pd.Timestamp(d):%Y-%m-%d}" for d in dates.values] if period == "Y" else None}
    return res


def swing_month_test(close, paths, eras, move=0.10, n_paths=300):
    tp = swings(close, move)
    names = MONTHS
    out = {"move": move}
    sim_counts = {"trough": [], "peak": []}
    for P in paths[:n_paths]:
        s = pd.Series(np.exp(P), index=close.index)
        t2 = swings(s, move)
        for kind in ("trough", "peak"):
            sim_counts[kind].append(np.bincount([d.month - 1 for d, k, _ in t2 if k == kind], minlength=12))
    for kind in ("trough", "peak"):
        obs = np.bincount([d.month - 1 for d, k, _ in tp if k == kind], minlength=12)
        sims = np.array(sim_counts[kind]).astype(float)
        # scale simulated counts to the observed total, so the test is about *where* turns fall, not how many
        tot = sims.sum(axis=1, keepdims=True)
        share = np.where(tot > 0, sims / np.maximum(tot, 1), 1 / 12)
        exp = share.mean(axis=0) * obs.sum()
        chi = lambda c, n: float((((c - share.mean(axis=0) * n) ** 2) / np.maximum(share.mean(axis=0) * n, 0.5)).sum())
        c_obs = chi(obs, obs.sum())
        c_sims = np.array([chi(s, s.sum()) for s in sims if s.sum() > 0])
        p = float((np.sum(c_sims >= c_obs) + 1) / (len(c_sims) + 1))
        top = int(np.argmax(obs - exp))
        era = {}
        for h, (a, b) in eras.items():
            era[h] = np.bincount([d.month - 1 for d, k, _ in tp if k == kind and a <= f"{d:%Y-%m-%d}" <= b], minlength=12).tolist()
        out["lows" if kind == "trough" else "highs"] = {"counts": obs.tolist(), "expected": np.round(exp, 2).tolist(), "p": round(p, 4), "n": int(obs.sum()),
                                                         "top": names[top], "top_excess": round(float(obs[top] - exp[top]), 1), "eras": era,
                                                         "dates": [f"{d:%Y-%m-%d}" for d, k, _ in tp if k == kind]}
    return out


def verdict(p_adj, era_ok):
    if p_adj < 0.05 and era_ok:
        return "holds"
    if p_adj < 0.05:
        return "era"
    return "hint" if p_adj < 0.20 else "no"


# ---------------------------------------------------------------- per asset

def analyse(aid, name, close, eras, nifty_years=None):
    res = {"id": aid, "name": name, "eras": list(eras), "start": f"{close.index[0]:%Y-%m-%d}", "end": f"{close.index[-1]:%Y-%m-%d}"}
    m = period_returns(close, "ME").iloc[1:]
    w = period_returns(close, "W-FRI").iloc[1:]
    q = period_returns(close, "QE").iloc[1:]
    y = period_returns(close, "YE").iloc[1:]
    wk = np.minimum(w.index.isocalendar().week.values.astype(int), 52)
    res["month"] = profile(m, m.index.month.values, list(range(1, 13)), MONTHS, eras, 6)
    res["week"] = profile(w, wk, list(range(1, 53)), [f"W{i}" for i in range(1, 53)], eras, 13)
    res["quarter"] = profile(q, q.index.quarter.values, [1, 2, 3, 4], ["Q1", "Q2", "Q3", "Q4"], eras, 2)
    yrs = [{"year": int(d.year), "ret": round(float((np.exp(v / 100) - 1) * 100), 1)} for d, v in y.items()]
    res["years"] = {"all": yrs, "best": sorted(yrs, key=lambda r: -r["ret"])[:5], "worst": sorted(yrs, key=lambda r: r["ret"])[:5],
                    "up_share": round(float((y > 0).mean()), 3)}
    if nifty_years is not None:
        j = pd.concat([y.rename("s"), nifty_years.rename("n")], axis=1).dropna()
        res["years"]["corr_with_nifty"] = round(float(j.s.corr(j.n)), 2)
        res["years"]["same_direction"] = round(float((np.sign(j.s) == np.sign(j.n)).mean()), 2)
    # timing
    paths = boot_logpaths(close, N_PATHS)
    res["timing"] = {
        "year_month": timing_test(close, paths, eras, "Y", month_bin, 12, MONTHS, "Month of each year's low / high"),
        "quarter_month": timing_test(close, paths, eras, "Q", month_in_quarter_bin, 3, ["1st month", "2nd month", "3rd month"], "Month of the quarter holding each quarter's low / high"),
        "month_part": timing_test(close, paths, eras, "M", part_of_month_bin_factory(close.index), 4, ["Days 1–5", "Days 6–10", "Days 11–15", "Day 16 on"], "Part of the month holding each month's low / high"),
    }
    res["swings"] = swing_month_test(close, paths, eras)
    # Holm across this asset's tests
    tests = [("month spread", res["month"]["p_spread"]), ("week spread", res["week"]["p_spread"]), ("quarter spread", res["quarter"]["p_spread"])]
    for k in ("month", "week"):
        if res[k]["persistence"]:
            tests.append((f"{k} persistence", res[k]["persistence"]["p"]))
    for k, t in res["timing"].items():
        tests += [(f"{k} low", t["low"]["p"]), (f"{k} high", t["high"]["p"])]
    tests += [("swing lows", res["swings"]["lows"]["p"]), ("swing highs", res["swings"]["highs"]["p"])]
    adj = holm([p for _, p in tests])
    res["tests"] = [{"name": n, "p": round(p, 4), "p_adj": round(float(a), 4)} for (n, p), a in zip(tests, adj)]
    # verdicts with era checks
    vd = {}
    for t in res["tests"]:
        n = t["name"]
        era_ok = True
        if n.endswith(" spread"):
            k = n.split()[0]
            pr = res[k]["persistence"]
            era_ok = bool(pr and pr["rho"] > 0 and pr["p"] < 0.10) if k != "quarter" else True
        elif n.endswith(" persistence"):
            era_ok = True
        elif n.startswith("swing"):
            key = "lows" if "lows" in n else "highs"
            s = res["swings"][key]
            tops = [names_top(s["eras"][h], s["expected"]) for h in eras]
            era_ok = tops[0] == tops[1]
        else:
            k, kind = n.rsplit(" ", 1)
            e = res["timing"][k][kind]["eras"]
            era_ok = all(e[h]["p"] < 0.10 for h in eras) and len({e[h]["top"] for h in eras}) == 1
        t["verdict"] = verdict(t["p_adj"], era_ok)
        vd[n] = t["verdict"]
    return res


def names_top(counts, expected):
    c = np.array(counts, float)
    e = np.array(expected, float)
    e = e / e.sum() * c.sum() if e.sum() else e
    return int(np.argmax(c - e))


def main():
    out = {}
    nifty_years = None
    for aid, name, close, eras in assets():
        print(f"… {name}", flush=True)
        r = analyse(aid, name, close, eras, nifty_years)
        if aid == "NIFTY":
            nifty_years = period_returns(close, "YE").iloc[1:]
        out[aid] = r
        print(f"  month best {r['month']['best']} worst {r['month']['worst']} spread p {r['month']['p_spread']} persistence {r['month']['persistence'] and (r['month']['persistence']['rho'], r['month']['persistence']['p'])}")
        print(f"  week best {r['week']['best']} worst {r['week']['worst']} spread p {r['week']['p_spread']} persistence {r['week']['persistence'] and (r['week']['persistence']['rho'], r['week']['persistence']['p'])}")
        print(f"  quarter best {r['quarter']['best']} worst {r['quarter']['worst']} p {r['quarter']['p_spread']}")
        print(f"  years best {[(b['year'], b['ret']) for b in r['years']['best'][:3]]} worst {[(b['year'], b['ret']) for b in r['years']['worst'][:3]]} corr w nifty {r['years'].get('corr_with_nifty')}")
        for k, t in r["timing"].items():
            for kind in ("low", "high"):
                x = t[kind]
                print(f"  {k:14s} {kind:4s} top {x['top']} (+{x['top_excess']}) p {x['p']}  counts {x['counts']}  exp {x['expected']}  eras {[(h, x['eras'][h]['top'], x['eras'][h]['p']) for h in x['eras']]}")
        for kind in ("lows", "highs"):
            s = r["swings"][kind]
            print(f"  swing {kind} top {s['top']} (+{s['top_excess']}) p {s['p']} n {s['n']} counts {s['counts']}")
        print("  passes:", [(t["name"], t["p_adj"], t["verdict"]) for t in r["tests"] if t["verdict"] in ("holds", "era")])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "seasons_turns.json").write_text(json.dumps(out, default=lambda o: None))


if __name__ == "__main__":
    main()
