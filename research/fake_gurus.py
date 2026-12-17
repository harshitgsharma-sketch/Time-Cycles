"""#6 A null distribution of fake gurus. Pre-registered (H6.1-H6.3).

H6.1 Luck percentile for each scored creator: their hit rate and signed return vs 20,000 matched fake callers (same
     dates and bull/bear mix, directions reshuffled), and vs fakes calling on random dates in the same span.
H6.2 Rule mining: ~10,000 astrology/calendar rules (sidereal planet signs, retrogrades, aspects, Moon phase and
     nakshatra, weekday, month, and fast x slow conjunctions) x bull/bear x 5 horizons, "discovered" on the Sensex
     1997-2011 and followed 2012-2026. Do the best in-sample rules keep any edge?
H6.3 Audience selection: 1,000 zero-skill gurus making one monthly call each on the real Sensex; followers watch the
     best records. What does a famous no-skill guru's record look like, and how many calls tell 55% from luck?

    .venv/bin/python research/fake_gurus.py   -> research/out/fake_gurus.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402

RNG = np.random.default_rng(606)
NAK = 360 / 27


# ------------------------------------------------------------------ H6.1

def h61() -> dict:
    out = {}
    for f in sorted(lab.OUT.glob("*_calls_scored.json")):
        d = json.loads(f.read_text())
        calls = pd.DataFrame(d["calls"])
        idx = calls["index"].iloc[0]
        sym = {"NIFTY": "^NSEI", "BANKNIFTY": "^NSEBANK", "SPX": "^GSPC"}[idx]
        px = lab.close(sym, "2015-01-01")
        res = {"creator": f.stem.replace("_calls_scored", "").replace("_", " ").title(), "index": idx, "calls": len(calls)}
        for h in (21, 63):
            c = calls[calls[f"ret_{h}"].notna()]
            dirs = np.where(c["call"] == "bull", 1, -1)
            rets = c[f"ret_{h}"].to_numpy(float)
            hit = float(np.mean(np.sign(rets) == dirs))
            sig = float(np.mean(dirs * rets))
            # matched: reshuffle directions over the same dates
            ph = np.array([np.mean(np.sign(rets) == RNG.permutation(dirs)) for _ in range(20000)])
            ps = np.array([np.mean(RNG.permutation(dirs) * rets) for _ in range(20000)])
            # random dates in the same span, same bull share
            lo, hi = px.index.searchsorted(pd.Timestamp(c["entry_date"].min())), px.index.searchsorted(pd.Timestamp(c["entry_date"].max()))
            hi = min(hi, len(px) - h - 1)
            fwd = (px.shift(-h) / px - 1).values
            rd = []
            for _ in range(5000):
                pos = RNG.integers(lo, hi + 1, size=len(c))
                rd.append(np.mean(np.sign(fwd[pos]) == RNG.permutation(dirs)))
            rd = np.array(rd)
            res[f"h{h}"] = {"n": len(c), "hit_rate": hit, "signed_return_pct": sig * 100,
                            "luck_percentile_hits": float(np.mean(ph < hit) * 100),
                            "luck_percentile_signed": float(np.mean(ps < sig) * 100),
                            "random_date_percentile": float(np.mean(rd < hit) * 100),
                            "always_long_hit_rate": float(np.mean(rets > 0))}
        out[res["creator"]] = res
    return out


# ------------------------------------------------------------------ H6.2

def conditions(days: pd.DatetimeIndex) -> tuple[np.ndarray, list[str], np.ndarray]:
    """Boolean condition matrix (days x conditions), names, and whether each is 'fast' (for conjunctions)."""
    eph = pd.read_csv(lab.DATA / "ephemeris_daily.csv", parse_dates=["date"], index_col="date").reindex(days, method="ffill")
    ay = eph["ayanamsa"]
    cols, names, fast = [], [], []

    def add(mask, name, is_fast):
        mask = np.asarray(mask, bool)
        if mask.sum() >= 30:
            cols.append(mask)
            names.append(name)
            fast.append(is_fast)

    signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    slow_planets = ["sun", "mercury", "venus", "mars", "jupiter", "saturn", "rahu"]
    for p in slow_planets:
        sid = ((eph[p] - ay) % 360 // 30).astype(int).values
        for k in range(12):
            add(sid == k, f"{p.title()} in {signs[k]}", False)
    full = eph.reindex(pd.date_range(days[0] - pd.Timedelta(days=3), days[-1]), method="ffill")
    for p in ["mercury", "venus", "mars", "jupiter", "saturn"]:
        dlon = ((full[p].diff() + 180) % 360 - 180).reindex(days).values
        add(dlon < 0, f"{p.title()} retrograde", False)
    bodies = ["sun", "mercury", "venus", "mars", "jupiter", "saturn", "rahu"]
    for i, a in enumerate(bodies):
        for b in bodies[i + 1:]:
            ang = np.abs((eph[a] - eph[b] + 180) % 360 - 180).values
            for asp, deg in (("conjunct", 0), ("sextile", 60), ("square", 90), ("trine", 120), ("opposite", 180)):
                add(np.abs(ang - deg) <= 5, f"{a.title()} {asp} {b.title()}", False)
    el = eph["elongation"].values % 360
    for k in range(8):
        add((el // 45).astype(int) == k, f"Moon phase {k + 1}/8", True)
    nak = (((eph["moon"] - ay) % 360) // NAK).astype(int).values
    for k in range(27):
        add(nak == k, f"Moon in nakshatra {k + 1}", True)
    for k, wd in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri"]):
        add(days.weekday == k, wd, True)
    for m in range(1, 13):
        add(days.month == m, f"Month {m}", False)
    C = np.column_stack(cols)
    F = np.array(fast)
    # conjunctions: every fast condition x every slow condition
    fi, si = np.where(F)[0], np.where(~F)[0]
    conj, cnames = [], []
    for a in fi:
        sub = C[:, si] & C[:, [a]]
        keep = sub.sum(0) >= 30
        conj.append(sub[:, keep])
        cnames += [f"{names[a]} & {names[s]}" for s in si[keep]]
    C2 = np.column_stack([C] + conj)
    return C2, names + cnames, np.concatenate([F, np.zeros(len(cnames), bool)])


def h62(shift: int | None = None, C_names=None) -> dict:
    """shift: circularly shift the market's daily returns by this many days (the null: same planets, broken link)."""
    px = lab.sensex()
    days = px.index
    if shift is not None:
        r = np.log(px).diff().fillna(0).values
        px = pd.Series(np.exp(np.cumsum(np.roll(r, shift))), index=days)
    H = [1, 3, 5, 10, 21]
    up = np.column_stack([(px.shift(-h) / px - 1 > 0).values.astype(float) for h in H])
    valid = np.column_stack([(px.shift(-h).notna()).values for h in H])
    C, names, _ = C_names if C_names is not None else conditions(days)
    split = days < "2012-01-01"
    res = {}

    def rates(sel):
        Cs = C[sel].astype(np.float32)
        out = np.zeros((C.shape[1], len(H)))
        cnt = np.zeros((C.shape[1], len(H)))
        for j in range(len(H)):
            v = valid[sel, j].astype(np.float32)
            u = (up[sel, j] * valid[sel, j]).astype(np.float32)
            cnt[:, j] = Cs.T @ v
            out[:, j] = (Cs.T @ u) / np.maximum(cnt[:, j], 1)
        base = np.array([(up[sel, j] * valid[sel, j]).sum() / valid[sel, j].sum() for j in range(len(H))])
        return out, cnt, base

    r_is, n_is, b_is = rates(split)
    r_os, n_os, b_os = rates(~split)
    # rules: condition x horizon x direction. Excess hit = rate - base (bull) or (1-rate) - (1-base) (bear)
    ex_is = np.concatenate([r_is - b_is, -(r_is - b_is)], axis=0)
    ex_os = np.concatenate([r_os - b_os, -(r_os - b_os)], axis=0)
    nn_is = np.concatenate([n_is, n_is], axis=0)
    nn_os = np.concatenate([n_os, n_os], axis=0)
    ok = (nn_is >= 40) & (nn_os >= 40)
    e_is, e_os = ex_is[ok], ex_os[ok]
    total_rules = int(ok.sum())
    # z-score in sample (binomial approx, crude since horizons overlap)
    se_is = np.sqrt(0.25 / nn_is[ok])
    z_is = e_is / se_is
    for tag, score in (("by excess hit rate", e_is), ("by z-score", z_is)):
        thr = np.quantile(score, 0.99)
        top = score >= thr
        res[tag] = {"rules_selected": int(top.sum()), "in_sample_excess_pts": float(e_is[top].mean() * 100),
                    "out_of_sample_excess_pts": float(e_os[top].mean() * 100),
                    "out_of_sample_ci95": [float(np.percentile(e_os[top], 2.5) * 100), float(np.percentile(e_os[top], 97.5) * 100)],
                    "share_still_positive_oos": float(np.mean(e_os[top] > 0)),
                    "t_oos_mean": float(e_os[top].mean() / (e_os[top].std(ddof=1) / np.sqrt(top.sum())))}
    rho = stats.spearmanr(e_is, e_os)
    # examples
    cond_idx = np.tile(np.arange(C.shape[1])[:, None], (2, len(H)))[ok]
    hor = np.tile(np.array(H)[None, :], (2 * C.shape[1], 1))[ok]
    dirn = np.concatenate([np.full((C.shape[1], len(H)), "bull"), np.full((C.shape[1], len(H)), "bear")])[ok]
    o = np.argsort(-z_is)[:15]
    examples = [{"rule": f"{dirn[i]} for {hor[i]} days when {names[cond_idx[i]]}", "in_sample_excess_pts": round(float(e_is[i] * 100), 1),
                 "out_of_sample_excess_pts": round(float(e_os[i] * 100), 1), "days_in_sample": int(nn_is[ok][i])} for i in o]
    return {"conditions": len(names), "rules_tested": total_rules, "horizons": H,
            "in_sample": "Sensex Jul 1997 - Dec 2011", "out_of_sample": "Jan 2012 - Dec 2026",
            "selection": res, "rank_corr_is_vs_oos": float(rho.correlation), "rank_corr_p": float(rho.pvalue),
            "best_in_sample_examples": examples}


# ------------------------------------------------------------------ H6.3

def h63() -> dict:
    m = lab.sensex().resample("ME").last()
    r = (m.shift(-1) / m - 1).dropna().values  # next month's return for each month's call
    T = len(r)
    G = 1000
    bull_p = 0.6
    calls = np.where(RNG.random((G, T)) < bull_p, 1, -1)
    hits = (np.sign(r)[None, :] == calls)
    cum = np.cumsum(hits, axis=1)
    out = {"months": T, "gurus": G, "bull_share": bull_p, "market_up_share": float(np.mean(r > 0))}
    # 'fame' after 3 years: top 10 by record
    for yrs in (2, 3, 5):
        t = 12 * yrs
        rec = cum[:, t - 1] / t
        top = np.argsort(-rec)[:10]
        after = hits[top, t:].mean()
        out[f"famous_after_{yrs}y"] = {"record_at_fame": float(rec[top].mean()), "best_record": float(rec[top].max()),
                                       "hit_rate_after_fame": float(after),
                                       "naive_p_value_of_typical_famous": float(stats.binomtest(int(round(rec[top].mean() * t)), t, 0.5, alternative="greater").pvalue)}
    full = cum[:, -1] / T
    out["best_full_record"] = float(full.max())
    out["share_beating_60pct_over_3y"] = float(np.mean(cum[:, 35] / 36 >= 0.6))
    # calls needed: 80% power to tell 55% from 50% (one-sided 5%), and for 60%
    def need(pt):
        for n in range(10, 5000):
            k = stats.binom.ppf(0.95, n, 0.5) + 1
            if stats.binom.sf(k - 1, n, pt) >= 0.8:
                return n
    out["calls_needed_55pct"] = need(0.55)
    out["calls_needed_60pct"] = need(0.60)
    return out


def main() -> None:
    res = {"H6_1": h61()}
    print(json.dumps(res["H6_1"], indent=1))
    res["H6_3"] = h63()
    print(json.dumps(res["H6_3"], indent=1))
    days = lab.sensex().index
    CN = conditions(days)
    res["H6_2"] = h62(C_names=CN)
    null = {"by z-score": [], "by excess hit rate": [], "rank_corr": []}
    n = len(days)
    for k in range(200):
        sh = int(RNG.integers(int(n * 0.15), int(n * 0.85)))
        z = h62(shift=sh, C_names=CN)
        for tag in ("by z-score", "by excess hit rate"):
            null[tag].append(z["selection"][tag]["out_of_sample_excess_pts"])
        null["rank_corr"].append(z["rank_corr_is_vs_oos"])
    real = res["H6_2"]
    res["H6_2"]["shift_null"] = {
        "runs": 200,
        **{tag: {"null_mean_oos_pts": float(np.mean(null[tag])), "null_95": float(np.percentile(null[tag], 95)),
                 "p": lab.perm_p(real["selection"][tag]["out_of_sample_excess_pts"], np.array(null[tag]), "greater")}
           for tag in ("by z-score", "by excess hit rate")},
        "rank_corr": {"null_mean": float(np.mean(null["rank_corr"])), "null_95": float(np.percentile(null["rank_corr"], 95)),
                      "p": lab.perm_p(real["rank_corr_is_vs_oos"], np.array(null["rank_corr"]), "greater")}}
    print("shift null", json.dumps(res["H6_2"]["shift_null"], indent=1))
    print(json.dumps({k: v for k, v in res["H6_2"].items() if k != "best_in_sample_examples"}, indent=1))
    for e in res["H6_2"]["best_in_sample_examples"]:
        print("  ", e)
    lab.save("fake_gurus", res)


if __name__ == "__main__":
    main()
