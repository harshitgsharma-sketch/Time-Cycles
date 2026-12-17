"""#7 Twins around the world: do the repo's Indian findings replicate in 30 markets? Pre-registered (H7.1-H7.5).

H7.1 turn of month (last day + first 3) vs other days, per market, pooled by random-effects meta-analysis
H7.2 days +1..+3 after each market's *own* index-option expiry, controlling for turn of month (month fixed effects),
     pooled over markets that have one (India excluded from the pool, reported alongside)
H7.3 Halloween: Nov-Apr vs May-Oct monthly returns
H7.4 where India ranks (exploratory)
H7.5 is the ~3.4-year (30-50 month) cycle global and phase-aligned? Deviation: the pre-registered null (one shared phase
     scramble) leaves relative phases untouched, so it can't test anything. Instead: cross-market phase-locking in the
     30-50 month band vs the same measure in neighbouring bands (is the Kitchin band special?), plus an
     independent-scramble null (is there any alignment at all?).

    .venv/bin/python research/world_twins.py   -> research/out/world_twins.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import hilbert

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402

RNG = np.random.default_rng(707)
MARKETS = [  # symbol, name, expiry rule
    ("^GSPC", "US S&P 500", "3fri"), ("^GSPTSE", "Canada", "3fri"), ("^MXX", "Mexico", "3fri"), ("^BVSP", "Brazil", "br"),
    ("^FTSE", "UK", "3fri"), ("^GDAXI", "Germany", "3fri"), ("^FCHI", "France", "3fri"), ("^AEX", "Netherlands", "3fri"),
    ("^SSMI", "Switzerland", "3fri"), ("^IBEX", "Spain", "3fri"), ("^BFX", "Belgium", "3fri"), ("^OMX", "Sweden", "3fri"),
    ("^ATX", "Austria", "3fri"), ("FTSEMIB.MI", "Italy", "3fri"), ("^OMXC25", "Denmark", "3fri"), ("^ISEQ", "Ireland", "none"),
    ("^N225", "Japan", "2fri"), ("^KS11", "Korea", "2thu"), ("^TWII", "Taiwan", "3wed"), ("^HSI", "Hong Kong", "hk"),
    ("^AXJO", "Australia", "3thu"), ("^NZ50", "New Zealand", "none"), ("000001.SS", "China (Shanghai)", "none"),
    ("^STI", "Singapore", "none"), ("^JKSE", "Indonesia", "none"), ("^KLSE", "Malaysia", "none"),
    ("^TA125.TA", "Israel", "none"), ("XU100.IS", "Turkey", "none"), ("^BSESN", "India (Sensex)", "nse"),
]
START = "1993-01-01"


def clean_returns(px: pd.Series) -> pd.Series:
    r = lab.logret(px[px.index >= START])
    # drop stale-price runs (zero returns 3+ days in a row are holidays filled by Yahoo) and absurd prints
    r = r[(r != 0) | (r.shift(1) != 0)]
    return r[np.abs(r) < 0.25]


def per_market(sym: str, name: str, rule: str) -> dict:
    px = lab.close(sym)
    r = clean_returns(px)
    days = r.index
    y = r.values * 1e4
    n = len(days)
    f, l = lab.month_position(days)
    tom = ((l == -1) | (f <= 3)).astype(float)
    t1 = lab.ols_nw(y, np.column_stack([np.ones(n), tom]), ["const", "tom"])
    out = {"name": name, "symbol": sym, "rule": rule, "from": f"{days[0]:%Y-%m-%d}", "days": n,
           "tom_bp": t1["coef"]["tom"]["b"], "tom_se": t1["coef"]["tom"]["se"]}
    mid = days[n // 2]
    for tag, sel in (("tom_first_half", days < mid), ("tom_second_half", days >= mid)):
        fit = lab.ols_nw(y[sel], np.column_stack([np.ones(sel.sum()), tom[sel]]), ["c", "t"])
        out[tag] = fit["coef"]["t"]["b"]
    # since 2013 (the era when India's turn of month faded)
    sel = days >= "2013-01-01"
    out["tom_since_2013"] = lab.ols_nw(y[sel], np.column_stack([np.ones(sel.sum()), tom[sel]]), ["c", "t"])["coef"]["t"]["b"]
    if rule != "none":
        ex = lab.world_expiry(days, rule, start="2000-06-01" if rule == "nse" else None)
        post = lab.days_after(n, ex, 1, 3).astype(float)
        day1 = lab.days_after(n, ex, 1, 1).astype(float)
        g = pd.factorize(days.to_period("M"))[0]
        yd = lab.demean_by(y, g)
        X = np.column_stack([lab.demean_by(tom, g), lab.demean_by(post, g)])
        fit = lab.ols_nw(yd, X, ["tom", "post"])
        out["post_expiry_bp"] = fit["coef"]["post"]["b"]
        out["post_expiry_se"] = fit["coef"]["post"]["se"]
        fit1 = lab.ols_nw(yd, np.column_stack([lab.demean_by(tom, g), lab.demean_by(day1, g)]), ["tom", "d1"])
        out["day1_bp"] = fit1["coef"]["d1"]["b"]
        out["day1_se"] = fit1["coef"]["d1"]["se"]
        out["overlap_share_with_tom"] = float((post * tom).sum() / max(post.sum(), 1))
    # Halloween on monthly returns
    m = np.log(px[px.index >= START].resample("ME").last()).diff().dropna() * 1e4
    win = m.index.month.isin([11, 12, 1, 2, 3, 4]).astype(float)
    h = lab.ols_nw(m.values, np.column_stack([np.ones(len(m)), win]), ["c", "winter"], lags=3)
    out["halloween_bp_month"] = h["coef"]["winter"]["b"]
    out["halloween_se"] = h["coef"]["winter"]["se"]
    return out


def band_phase(logp: pd.DataFrame, lo: float, hi: float) -> np.ndarray:
    """Band-pass (FFT, months lo..hi) of linearly detrended log prices, then Hilbert phase. Columns = markets."""
    X = logp.values.copy()
    t = np.arange(len(X))
    for j in range(X.shape[1]):
        X[:, j] -= np.polyval(np.polyfit(t, X[:, j], 1), t)
    F = np.fft.rfft(X, axis=0)
    freqs = np.fft.rfftfreq(len(X))  # cycles per month
    keep = (freqs >= 1 / hi) & (freqs <= 1 / lo)
    F[~keep] = 0
    B = np.fft.irfft(F, n=len(X), axis=0)
    return np.angle(hilbert(B, axis=0))


def plv(ph: np.ndarray, trim: int = 24) -> float:
    """Average pairwise phase-locking value (trim band-pass edge effects)."""
    ph = ph[trim:-trim]
    k = ph.shape[1]
    vals = []
    for a in range(k):
        for b in range(a + 1, k):
            vals.append(np.abs(np.mean(np.exp(1j * (ph[:, a] - ph[:, b])))))
    return float(np.mean(vals))


def phase_scramble_independent(X: np.ndarray) -> np.ndarray:
    F = np.fft.rfft(X - X.mean(0), axis=0)
    ang = RNG.uniform(0, 2 * np.pi, F.shape)
    ang[0] = 0
    return np.fft.irfft(np.abs(F) * np.exp(1j * ang), n=len(X), axis=0) + X.mean(0)


def h75() -> dict:
    cols = {}
    for sym, name, _ in MARKETS:
        s = lab.close(sym)
        s = s[s.index >= "1994-01-01"].resample("ME").last()
        if s.index[0] <= pd.Timestamp("1994-02-28"):
            cols[name] = np.log(s)
    P = pd.DataFrame(cols).dropna()
    bands = [(12, 20), (20, 30), (30, 50), (50, 80), (80, 120)]
    by_band = {f"{lo}-{hi} months": plv(band_phase(P, lo, hi)) for lo, hi in bands}
    kitchin = by_band["30-50 months"]
    # null 1: independent phase scrambles (no cross-market link at all)
    null_ind = []
    for _ in range(300):
        S = pd.DataFrame(phase_scramble_independent(P.values), index=P.index, columns=P.columns)
        null_ind.append(plv(band_phase(S, 30, 50)))
    # null 2: is the Kitchin band more aligned than its neighbours? Bootstrap markets (resample columns)
    diffs = []
    neigh = ["20-30 months", "50-80 months"]
    for _ in range(300):
        pick = RNG.choice(P.shape[1], P.shape[1], replace=True)
        Q = P.iloc[:, pick]
        Q.columns = range(Q.shape[1])
        k = plv(band_phase(Q, 30, 50))
        nb = np.mean([plv(band_phase(Q, 20, 30)), plv(band_phase(Q, 50, 80))])
        diffs.append(k - nb)
    diffs = np.array(diffs)
    # the global cycle's timing: band-passed average of all markets, troughs
    g = P.mean(axis=1).to_frame("g")
    B = band_phase(g, 30, 50)[:, 0]
    troughs = [f"{P.index[i]:%Y-%m}" for i in range(1, len(B) - 1) if np.cos(B[i]) < -0.99 and (B[i - 1] < B[i] or True)]
    tr = []
    for i in range(24, len(B) - 24):
        if (B[i - 1] < -np.pi / 2 <= B[i]) or (np.sign(np.sin(B[i - 1])) != np.sign(np.sin(B[i])) and np.cos(B[i]) < 0):
            tr.append(f"{P.index[i]:%Y-%m}")
    return {"markets": list(P.columns), "months": len(P), "from": f"{P.index[0]:%Y-%m}",
            "plv_by_band": by_band, "kitchin_plv": kitchin,
            "null_independent_95": float(np.percentile(null_ind, 95)), "p_any_alignment": lab.perm_p(kitchin, np.array(null_ind), "greater"),
            "kitchin_minus_neighbours": float(kitchin - np.mean([by_band[b] for b in neigh])),
            "kitchin_minus_neighbours_ci95": [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))],
            "p_kitchin_special": float(np.mean(diffs <= 0)), "global_cycle_turns": tr[:40]}


def main() -> None:
    rows = []
    for sym, name, rule in MARKETS:
        try:
            rows.append(per_market(sym, name, rule))
            print(f"{name:18s} ToM {rows[-1]['tom_bp']:+6.1f} (se {rows[-1]['tom_se']:.1f})  since2013 {rows[-1]['tom_since_2013']:+6.1f}"
                  + (f"  post-exp {rows[-1]['post_expiry_bp']:+6.1f} (se {rows[-1]['post_expiry_se']:.1f})  day1 {rows[-1]['day1_bp']:+6.1f}" if 'post_expiry_bp' in rows[-1] else "")
                  + f"  Halloween {rows[-1]['halloween_bp_month']:+6.1f}")
        except Exception as e:
            print(name, "failed", e)
    D = pd.DataFrame(rows)
    india = D["name"].str.startswith("India")
    res = {"markets": rows}
    res["H7_1_tom"] = lab.meta_random(D.loc[~india, "tom_bp"], D.loc[~india, "tom_se"])
    res["H7_1_tom"]["share_positive"] = float((D.loc[~india, "tom_bp"] > 0).mean())
    res["H7_1_tom_since_2013_share_positive"] = float((D.loc[~india, "tom_since_2013"] > 0).mean())
    res["H7_1_tom_halves_mean"] = {"first": float(D.loc[~india, "tom_first_half"].mean()), "second": float(D.loc[~india, "tom_second_half"].mean()),
                                   "since_2013": float(D.loc[~india, "tom_since_2013"].mean())}
    E = D[(~india) & D["post_expiry_bp"].notna()]
    res["H7_2_post_expiry"] = lab.meta_random(E["post_expiry_bp"], E["post_expiry_se"])
    res["H7_2_day1"] = lab.meta_random(E["day1_bp"], E["day1_se"])
    res["H7_2_markets"] = int(len(E))
    res["H7_3_halloween"] = lab.meta_random(D.loc[~india, "halloween_bp_month"], D.loc[~india, "halloween_se"])
    res["H7_3_halloween"]["share_positive"] = float((D.loc[~india, "halloween_bp_month"] > 0).mean())
    ind = D[india].iloc[0]
    res["H7_4_india_rank"] = {"tom_rank_of": [int((D["tom_bp"] > ind["tom_bp"]).sum()) + 1, len(D)],
                              "day1_rank_of": [int((D["day1_bp"].dropna() > ind["day1_bp"]).sum()) + 1, int(D["day1_bp"].notna().sum())],
                              "india_tom_bp": ind["tom_bp"], "india_day1_bp": ind["day1_bp"], "india_post_bp": ind["post_expiry_bp"]}
    res["H7_5_kitchin"] = h75()
    fam = {"H7.1": res["H7_1_tom"]["p_one_pos"], "H7.2": res["H7_2_post_expiry"]["p_one_pos"],
           "H7.3": res["H7_3_halloween"]["p_one_pos"], "H7.5": res["H7_5_kitchin"]["p_kitchin_special"]}
    res["family"] = {k: {"p": v, "p_holm": a} for (k, v), a in zip(fam.items(), lab.holm(list(fam.values())))}
    lab.save("world_twins", res)
    for k in ("H7_1_tom", "H7_1_tom_halves_mean", "H7_1_tom_since_2013_share_positive", "H7_2_post_expiry", "H7_2_day1", "H7_3_halloween", "H7_4_india_rank", "family"):
        print(k, res[k])
    print("H7.5", {k: v for k, v in res["H7_5_kitchin"].items() if k != "global_cycle_turns"})
    print("turns", res["H7_5_kitchin"]["global_cycle_turns"])


if __name__ == "__main__":
    main()
