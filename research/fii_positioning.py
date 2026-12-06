"""Derivatives positioning extremes vs the Nifty's next move (research/POSITIONING.md).

Claim (Rohit Srivastava, Indiacharts): when foreign investors hold a record short in index futures, or the crowd's
option buying reaches an extreme, the market is near a turn: short covering lifts it.

Data: NSE participant-wise open interest, daily from Jan 2012 (research/fetch_participant_oi.py), Nifty closes (Yahoo).
Signals, each read at a day's close:
  FII long share       FII index-futures longs / (longs + shorts)          low = foreign investors heavily short
  Client long share    Client index-futures longs / (longs + shorts)       retail traders' futures positioning
  Client call share    Client index call-option longs / (call + put longs)  retail call buying vs put buying
Each is turned into a past-only percentile against the previous 500 trading days (2 years; no look-ahead, and it
follows the large change in option volumes since 2019). Needs 250 days of history, so tests start in 2013.

Events: the first day a signal enters its bottom or top 10%, with no new event until the horizon has passed.
Returns: Nifty log return from the close of the NEXT day (the file is published after the close) over 5, 20 and 60
trading days.
Nulls (5,000 draws each):
  random    the same number of days drawn from all eligible days
  matched   days drawn with the same mix of prior-20-day-return quintiles (past-only). Positioning extremes happen
            after big moves, and this asks whether positioning adds anything beyond "the market already fell/rose".
Holm correction across all 18 tests (3 signals x 2 tails x 3 horizons) on the matched p-values.
Halves: 2013-2019 and 2020-.

    .venv/bin/python research/fii_positioning.py     -> research/out/fii_positioning.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.sources import yahoo_daily  # noqa: E402
from cycles.stats import holm  # noqa: E402

RNG = np.random.default_rng(23)
N_NULL = 5000
WIN, MIN_HIST = 500, 250
TAIL = 0.10
HORIZONS = (5, 20, 60)
SPLIT = "2020-01-01"
OI = ROOT / "data" / "nse_participant_oi.csv"
OUT = ROOT / "research" / "out" / "fii_positioning.json"


def past_pct(s: pd.Series) -> pd.Series:
    """Share of the previous WIN values strictly below today's (ties count half). Uses only past data."""
    v = s.to_numpy(float)
    out = np.full(len(v), np.nan)
    for i in range(MIN_HIST, len(v)):
        w = v[max(0, i - WIN):i]
        w = w[~np.isnan(w)]
        if len(w) >= MIN_HIST and not np.isnan(v[i]):
            out[i] = ((w < v[i]).sum() + 0.5 * (w == v[i]).sum()) / len(w)
    return pd.Series(out, s.index)


def load() -> tuple[pd.DataFrame, pd.Series]:
    oi = pd.read_csv(OI, dtype=str)
    oi["date"] = pd.to_datetime(oi["date"], format="%Y-%m-%d")
    for c in oi.columns[2:]:  # a few early files write numbers as "2,38,483.00"
        oi[c] = pd.to_numeric(oi[c].str.replace(",", "", regex=False), errors="coerce")
    p = oi.pivot(index="date", columns="party")
    # Sanity check: across all parties, index-futures longs must equal shorts. A day that fails (e.g. 22 Aug 2013,
    # whose file has its rows shifted by one party) is dropped.
    bad = (p["fut_idx_long"].sum(axis=1) - p["fut_idx_short"].sum(axis=1)).abs() > 0.01 * p["fut_idx_long"].sum(axis=1)
    if bad.any():
        print(f"dropping {int(bad.sum())} malformed days: {[str(d.date()) for d in p.index[bad]][:10]}")
    p = p[~bad]
    sig = pd.DataFrame({
        "FII long share": p[("fut_idx_long", "FII")] / (p[("fut_idx_long", "FII")] + p[("fut_idx_short", "FII")]),
        "Client long share": p[("fut_idx_long", "Client")] / (p[("fut_idx_long", "Client")] + p[("fut_idx_short", "Client")]),
        "Client call share": p[("opt_idx_call_long", "Client")] / (p[("opt_idx_call_long", "Client")] + p[("opt_idx_put_long", "Client")]),
    })
    px = yahoo_daily("^NSEI", start="2011-06-01")
    px = px[~px.index.duplicated()].dropna()
    sig = sig.reindex(px.index).ffill(limit=3)  # a missing file: carry yesterday's positions for up to 3 days
    sig = sig[sig.index >= oi["date"].min()]
    return sig, px


def forward(px: pd.Series, days: pd.DatetimeIndex, h: int) -> pd.Series:
    """Log return from the close one day after each date over h trading days."""
    lp = np.log(px)
    fwd = lp.shift(-(h + 1)) - lp.shift(-1)
    return fwd.reindex(days)


def events(pct: pd.Series, low: bool, h: int) -> list[pd.Timestamp]:
    zone = (pct <= TAIL) if low else (pct >= 1 - TAIL)
    zone = zone & pct.notna()
    out, block_until = [], -1
    prev = False
    for i, (d, z) in enumerate(zone.items()):
        if z and not prev and i > block_until:
            out.append(d)
            block_until = i + h
        prev = bool(z)
    return out


def null_p(obs: float, pool: np.ndarray, n: int, strata: np.ndarray | None = None, need: dict | None = None) -> tuple[float, float]:
    """Two-sided p of the event mean against random draws (optionally stratified). Returns (null mean, p)."""
    if strata is None:
        draws = np.array([pool[RNG.integers(0, len(pool), n)].mean() for _ in range(N_NULL)])
    else:
        groups = {g: pool[strata == g] for g in need}
        draws = np.array([np.concatenate([groups[g][RNG.integers(0, len(groups[g]), k)] for g, k in need.items() if k])
                          .mean() for _ in range(N_NULL)])
    mu = draws.mean()
    p = (np.sum(np.abs(draws - mu) >= abs(obs - mu)) + 1) / (N_NULL + 1)
    return float(mu), float(p)


def main() -> None:
    sig, px = load()
    pct = sig.apply(past_pct)
    lp = np.log(px)
    prior = past_pct((lp - lp.shift(20)).reindex(sig.index))
    prior_q = np.floor(prior.clip(0, 0.9999) * 5)  # 0..4

    res = {"data": {"first": str(sig.index[0].date()), "last": str(sig.index[-1].date()), "days": int(len(sig)),
                    "tested_from": str(pct.dropna().index[0].date())},
           "now": {}, "tests": [], "spearman_20d": {}}
    for name in sig:
        res["now"][name] = {"date": str(sig[name].dropna().index[-1].date()), "value": round(float(sig[name].dropna().iloc[-1]), 3),
                            "past_pct": round(float(pct[name].dropna().iloc[-1]), 3)}

    rows = []
    for h in HORIZONS:
        fwd = forward(px, sig.index, h)
        ok = fwd.notna() & prior_q.notna() & pct.notna().all(axis=1)
        pool, strata = fwd[ok].to_numpy(), prior_q[ok].to_numpy()
        for name in sig:
            for low in (True, False):
                ev = [d for d in events(pct[name], low, h) if ok.get(d, False)]
                if len(ev) < 5:
                    continue
                r = fwd.loc[ev].to_numpy()
                q = prior_q.loc[ev].to_numpy()
                need = {g: int((q == g).sum()) for g in range(5)}
                mu_r, p_r = null_p(r.mean(), pool, len(r))
                mu_m, p_m = null_p(r.mean(), pool, len(r), strata, need)
                first = [d for d in ev if d < pd.Timestamp(SPLIT)]
                second = [d for d in ev if d >= pd.Timestamp(SPLIT)]
                rows.append({
                    "signal": name, "tail": "bottom 10%" if low else "top 10%", "h": h, "n": len(r),
                    "mean_pct": round(100 * r.mean(), 2), "hit_up": round(float((r > 0).mean()), 2),
                    "random_mean_pct": round(100 * mu_r, 2), "p_random": round(p_r, 4),
                    "matched_mean_pct": round(100 * mu_m, 2), "p_matched": round(p_m, 4),
                    "prior20_quintiles": need,
                    "half1": {"n": len(first), "mean_pct": round(100 * fwd.loc[first].mean(), 2) if first else None},
                    "half2": {"n": len(second), "mean_pct": round(100 * fwd.loc[second].mean(), 2) if second else None},
                    "dates": [str(d.date()) for d in ev],
                })
    adj = holm([r["p_matched"] for r in rows])
    for r, a in zip(rows, adj):
        r["p_matched_holm"] = round(float(a), 4)
    res["tests"] = rows

    # Continuous check: percentile vs next 20 days, non-overlapping (every 20th day).
    fwd20 = forward(px, sig.index, 20)
    for name in sig:
        d = pd.DataFrame({"x": pct[name], "y": fwd20}).dropna().iloc[::20]
        rho, p = spearmanr(d["x"], d["y"])
        res["spearman_20d"][name] = {"n": len(d), "rho": round(float(rho), 3), "p": round(float(p), 4)}

    OUT.write_text(json.dumps(res, indent=1))
    print(f"data {res['data']}")
    print("now:", res["now"])
    print(f"{'signal':18} {'tail':10} {'h':>3} {'n':>3} {'mean%':>7} {'up%':>5} {'rand%':>6} {'p':>6} {'match%':>7} {'p':>6} {'holm':>6} {'H1':>12} {'H2':>12}")
    for r in rows:
        print(f"{r['signal']:18} {r['tail']:10} {r['h']:>3} {r['n']:>3} {r['mean_pct']:>7} {100*r['hit_up']:>5.0f} "
              f"{r['random_mean_pct']:>6} {r['p_random']:>6} {r['matched_mean_pct']:>7} {r['p_matched']:>6} {r['p_matched_holm']:>6} "
              f"{str(r['half1']['n'])+':'+str(r['half1']['mean_pct']):>12} {str(r['half2']['n'])+':'+str(r['half2']['mean_pct']):>12}")
    print("spearman 20d:", res["spearman_20d"])


if __name__ == "__main__":
    main()
