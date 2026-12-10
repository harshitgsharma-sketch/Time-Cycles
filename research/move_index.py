"""US bond volatility (MOVE index) vs the Nifty's next move (research/MOVE_INDEX.md).

Claim (Indraanil Guha, YouTube @IndraanilGuha): the MOVE index (implied volatility of US Treasuries) moves inversely
to the Nifty. Above 100 bond volatility is "very high", above 120 "dangerously high"; spikes bring Nifty drawdowns,
and once MOVE turns decisively down the Nifty rallies strongly (his examples: Apr 2025, Nov 2026).

Data: ^MOVE daily from Nov 2002, Nifty 50 (^NSEI) daily from Sep 2007, Sensex (^BSESN) from 2002 as a longer check.
Timing: MOVE is a US close, so an Indian trading day t uses the last MOVE print dated before t. Returns run from the
close of day t over h trading days (5, 20, 60).

Event tests (his thresholds, not tuned):
  spike    MOVE first closes above L (L = 100, 120)                        claim: Nifty falls
  turn     after a close above L in the last 20 days, MOVE closes below      claim: Nifty rallies
           its 20-day average for the first time
  No new event of the same kind until the horizon has passed.
Nulls (5,000 draws):
  random   the same number of days drawn from all days
  matched  days drawn with the same mix of prior-20-day Nifty return quintiles (past-only percentiles). Bond
           volatility spikes come with global sell-offs, so this asks whether MOVE adds anything beyond "the Nifty
           already fell".
Holm across all event tests (matched p).

Continuous tests:
  same-time  correlation of 20-day MOVE change with the 20-day Nifty return over the same window (his "mirror image")
  lead       OLS of the next 20-day Nifty return on the past 20-day MOVE change, controlling for the past 20-day Nifty
             return; Newey-West standard errors (lag 20) because windows overlap.
Halves: 2007-2016 and 2017-.

    .venv/bin/python research/move_index.py     -> research/out/move_index.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.sources import yahoo_daily  # noqa: E402
from cycles.stats import holm  # noqa: E402

RNG = np.random.default_rng(29)
N_NULL = 5000
HORIZONS = (5, 20, 60)
LEVELS = (100, 120)
LOOK = 20
SPLIT = "2017-01-01"
OUT = ROOT / "research" / "out" / "move_index.json"


def past_pct(s: pd.Series, win: int = 500, min_hist: int = 250) -> pd.Series:
    v = s.to_numpy(float)
    out = np.full(len(v), np.nan)
    for i in range(min_hist, len(v)):
        w = v[max(0, i - win):i]
        w = w[~np.isnan(w)]
        if len(w) >= min_hist and not np.isnan(v[i]):
            out[i] = ((w < v[i]).sum() + 0.5 * (w == v[i]).sum()) / len(w)
    return pd.Series(out, s.index)


def align_move(move: pd.Series, idx: pd.DatetimeIndex) -> pd.Series:
    """For each Indian trading day, the last MOVE close dated strictly before it."""
    m = move.copy()
    m.index = m.index + pd.Timedelta(days=1)  # a US close on day d is usable from day d+1
    return m.reindex(idx.union(m.index)).ffill().reindex(idx)


def forward(px: pd.Series, h: int) -> pd.Series:
    lp = np.log(px)
    return lp.shift(-h) - lp


def first_true(mask: pd.Series, h: int) -> list[pd.Timestamp]:
    out, block, prev = [], -1, False
    for i, (d, z) in enumerate(mask.items()):
        if z and not prev and i > block:
            out.append(d)
            block = i + h
        prev = bool(z)
    return out


def null_p(obs, pool, n, strata=None, need=None):
    if strata is None:
        draws = np.array([pool[RNG.integers(0, len(pool), n)].mean() for _ in range(N_NULL)])
    else:
        groups = {g: pool[strata == g] for g in need}
        draws = np.array([np.concatenate([groups[g][RNG.integers(0, len(groups[g]), k)] for g, k in need.items() if k]).mean()
                          for _ in range(N_NULL)])
    mu = draws.mean()
    return float(mu), float((np.sum(np.abs(draws - mu) >= abs(obs - mu)) + 1) / (N_NULL + 1))


def newey_west(y: np.ndarray, X: np.ndarray, lag: int):
    """OLS coefficients, Newey-West standard errors and two-sided p-values."""
    X = np.column_stack([np.ones(len(y)), X])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    u = y - X @ b
    g = X * u[:, None]
    S = g.T @ g
    for k in range(1, lag + 1):
        w = 1 - k / (lag + 1)
        G = g[k:].T @ g[:-k]
        S += w * (G + G.T)
    se = np.sqrt(np.diag(XtX_inv @ S @ XtX_inv))
    t = b / se
    return b, se, 2 * norm.sf(np.abs(t))


def run(name: str, px: pd.Series, move_raw: pd.Series) -> dict:
    px = px[~px.index.duplicated()].dropna()
    move = align_move(move_raw, px.index)
    keep = move.notna()
    px, move = px[keep], move[keep]
    lp = np.log(px)
    ret20_past = lp - lp.shift(20)
    prior_q = np.floor(past_pct(ret20_past).clip(0, 0.9999) * 5)
    res = {"index": name, "first": str(px.index[0].date()), "last": str(px.index[-1].date()), "days": int(len(px)),
           "events": [], "continuous": {}}

    ma = move.rolling(LOOK).mean()
    rows = []
    for h in HORIZONS:
        fwd = forward(px, h)
        ok = fwd.notna() & prior_q.notna()
        pool, strata = fwd[ok].to_numpy(), prior_q[ok].to_numpy()
        for L in LEVELS:
            above_recent = (move > L).rolling(LOOK, min_periods=1).max().astype(bool)
            kinds = {"spike": move > L, "turn": above_recent & (move < ma)}
            for kind, mask in kinds.items():
                ev = [d for d in first_true(mask, h) if ok.get(d, False)]
                if len(ev) < 5:
                    continue
                r = fwd.loc[ev].to_numpy()
                q = prior_q.loc[ev].to_numpy()
                need = {g: int((q == g).sum()) for g in range(5)}
                mu_r, p_r = null_p(r.mean(), pool, len(r))
                mu_m, p_m = null_p(r.mean(), pool, len(r), strata, need)
                h1 = [d for d in ev if d < pd.Timestamp(SPLIT)]
                h2 = [d for d in ev if d >= pd.Timestamp(SPLIT)]
                # Recent era alone (the creator's own examples are 2023-26), matched null drawn from 2017- days.
                p2 = None
                if len(h2) >= 5:
                    in2 = ok & (fwd.index >= pd.Timestamp(SPLIT))
                    q2 = prior_q.loc[h2].to_numpy()
                    _, p2 = null_p(fwd.loc[h2].mean(), fwd[in2].to_numpy(), len(h2), prior_q[in2].to_numpy(),
                                   {g: int((q2 == g).sum()) for g in range(5)})
                rows.append({"kind": kind, "level": L, "h": h, "n": len(r), "claim": "down" if kind == "spike" else "up",
                             "mean_pct": round(100 * r.mean(), 2), "hit_up": round(float((r > 0).mean()), 2),
                             "random_mean_pct": round(100 * mu_r, 2), "p_random": round(p_r, 4),
                             "matched_mean_pct": round(100 * mu_m, 2), "p_matched": round(p_m, 4),
                             "prior20_quintiles": need,
                             "half1": {"n": len(h1), "mean_pct": round(100 * fwd.loc[h1].mean(), 2) if h1 else None},
                             "half2": {"n": len(h2), "mean_pct": round(100 * fwd.loc[h2].mean(), 2) if h2 else None,
                                       "p_matched": round(p2, 4) if p2 is not None else None},
                             "dates": [str(d.date()) for d in ev]})
    for r, a in zip(rows, holm([r["p_matched"] for r in rows])):
        r["p_matched_holm"] = round(float(a), 4)
    res["events"] = rows

    # Same-time "mirror image": 20-day log change in MOVE vs 20-day Nifty return, non-overlapping.
    dmove = np.log(move) - np.log(move.shift(20))
    d = pd.DataFrame({"m": dmove, "n": ret20_past}).dropna().iloc[::20]
    rho, p = spearmanr(d["m"], d["n"])
    res["continuous"]["same_time_20d"] = {"n": len(d), "rho": round(float(rho), 3), "p": round(float(p), 4)}
    # Lead: does the past 20-day MOVE change predict the next 20 days, beyond the Nifty's own past 20 days?
    for label, lo, hi in (("all", None, None), ("half1", None, SPLIT), ("half2", SPLIT, None)):
        df = pd.DataFrame({"y": forward(px, 20), "dm": dmove, "r": ret20_past}).dropna()
        if lo: df = df[df.index >= lo]
        if hi: df = df[df.index < hi]
        z = (df - df.mean()) / df.std()
        b, se, pv = newey_west(z["y"].to_numpy(), z[["dm", "r"]].to_numpy(), 20)
        b1, se1, pv1 = newey_west(z["y"].to_numpy(), z[["dm"]].to_numpy(), 20)
        res["continuous"][f"lead_20d_{label}"] = {
            "n": len(df), "beta_dmove_alone": round(float(b1[1]), 3), "p_alone": round(float(pv1[1]), 4),
            "beta_dmove": round(float(b[1]), 3), "p_dmove": round(float(pv[1]), 4),
            "beta_own_past": round(float(b[2]), 3), "p_own_past": round(float(pv[2]), 4)}
    # Level: MOVE above/below 100 and 120 vs next 60 days (descriptive).
    f60 = forward(px, 60)
    res["continuous"]["level_next60"] = {
        f">{L}": {"share_days": round(float((move > L).mean()), 3), "mean_pct": round(100 * float(f60[move > L].mean()), 2),
                  "else_mean_pct": round(100 * float(f60[move <= L].mean()), 2)} for L in LEVELS}
    return res


def main() -> None:
    move = yahoo_daily("^MOVE", start="2002-01-01")
    move = move[~move.index.duplicated()].dropna()
    out = {"move_now": {"date": str(move.index[-1].date()), "value": round(float(move.iloc[-1]), 1),
                        "max_last_20": round(float(move.iloc[-20:].max()), 1),
                        "ma20": round(float(move.iloc[-20:].mean()), 1),
                        "past_pct": round(float(past_pct(move).iloc[-1]), 3)},
           "runs": []}
    for name, sym, start in (("Nifty 50", "^NSEI", "2007-01-01"), ("Sensex", "^BSESN", "2002-01-01")):
        out["runs"].append(run(name, yahoo_daily(sym, start=start), move))
    OUT.write_text(json.dumps(out, indent=1))
    print("MOVE now:", out["move_now"])
    for r in out["runs"]:
        print(f"\n== {r['index']} {r['first']} .. {r['last']} ({r['days']} days)")
        print(f"{'kind':6} {'L':>4} {'h':>3} {'n':>3} {'mean%':>7} {'up%':>5} {'rand%':>6} {'p':>6} {'match%':>7} {'p':>6} {'holm':>6} {'H1':>11} {'H2':>11}")
        for e in r["events"]:
            print(f"{e['kind']:6} {e['level']:>4} {e['h']:>3} {e['n']:>3} {e['mean_pct']:>7} {100*e['hit_up']:>5.0f} {e['random_mean_pct']:>6} "
                  f"{e['p_random']:>6} {e['matched_mean_pct']:>7} {e['p_matched']:>6} {e['p_matched_holm']:>6} "
                  f"{str(e['half1']['n'])+':'+str(e['half1']['mean_pct']):>11} {str(e['half2']['n'])+':'+str(e['half2']['mean_pct']):>11} p2={e['half2']['p_matched']}")
        for k, v in r["continuous"].items():
            print(k, v)


if __name__ == "__main__":
    main()
