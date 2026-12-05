"""Retail participation waves: do surges in retail interest mark tops (and fear spikes mark bottoms)? (research/FLOW_CYCLES.md)

Data: Google Trends, India, monthly Jan 2004 - Dec 2026 (research/retail/google_trends_india.csv; each term pulled on its
own, 0-100 scale; Dec 2026 is a partial month and is dropped): "demat account", "share market", "how to invest in share
market", "ipo" (retail interest), "stock market crash" (fear). Market: Sensex monthly closes (Yahoo ^BSESN, 1997-).

Signal (no look-ahead): log of this month's interest over the median of the previous 24 months ("surge").
Tests, per term, against the Sensex's next 6, 12 and 24 months:
  - rank correlation of surge with the forward return (claim: interest surges -> lower returns; fear surges -> higher)
  - top-fifth surge months: average forward return and chance of a 20% fall within 12 months
  - split by the past 12 months: a surge after a rally ("euphoria") vs after a fall ("panic")
Null: the surge series rotated against the market by at least 36 months (keeps both series' own persistence), 5,000 draws.
Holm correction across terms for the main test (12-month correlation).

    .venv/bin/python research/retail_waves.py     -> research/out/retail_waves.json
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

RNG = np.random.default_rng(2004)
N_NULL = 5000
OUT = ROOT / "research" / "out" / "retail_waves.json"
CLAIM = {"demat_account": -1, "share_market": -1, "how_to_invest_in_share_market": -1, "ipo": -1, "stock_market_crash": +1}


def load():
    g = pd.read_csv(ROOT / "research" / "retail" / "google_trends_india.csv", index_col=0, parse_dates=True)
    g = g[g.index < "2026-12-01"]
    sx = yahoo_daily("^BSESN", start="1997-01-01").dropna().resample("MS").last()
    return g, sx


def surge(s: pd.Series) -> pd.Series:
    base = s.shift(1).rolling(24, min_periods=18).median()
    return np.log((s + 1) / (base + 1))


def test_term(name: str, s: pd.Series, sx: pd.Series) -> dict:
    sg = surge(s)
    lp = np.log(sx)
    past12 = lp - lp.shift(12)
    out = {"months": int(sg.notna().sum())}
    for h in (6, 12, 24):
        fwd = lp.shift(-h) - lp
        d = pd.DataFrame({"sg": sg, "fwd": fwd, "past": past12}).dropna()
        x, y = d["sg"].values, d["fwd"].values
        real = spearmanr(x, y).statistic
        shifts = RNG.integers(36, len(x) - 36, N_NULL)
        null = np.array([spearmanr(np.roll(x, k), y).statistic for k in shifts])
        side = CLAIM[name]
        p = float((np.sum(null <= real) + 1) / (N_NULL + 1)) if side < 0 else float((np.sum(null >= real) + 1) / (N_NULL + 1))
        top = x >= np.quantile(x, 0.8)
        row = {"rank_corr": round(float(real), 3), "p": round(p, 4),
               "top_fifth_fwd_pct": round(float(np.expm1(y[top].mean())) * 100, 1),
               "other_fwd_pct": round(float(np.expm1(y[~top].mean())) * 100, 1)}
        if h == 12:
            mn = []
            for t in d.index:
                w = lp[t:].iloc[1:13]
                mn.append(float(w.min() - lp[t]) if len(w) else np.nan)
            mn = np.array(mn)
            row["crash20_within_12m_top_fifth"] = round(float(np.mean(mn[top] <= np.log(0.8))), 2)
            row["crash20_within_12m_other"] = round(float(np.mean(mn[~top] <= np.log(0.8))), 2)
            eu = top & (d["past"].values > 0)
            pa = top & (d["past"].values <= 0)
            row["euphoria_surge_months"] = int(eu.sum())
            row["euphoria_fwd_pct"] = round(float(np.expm1(y[eu].mean())) * 100, 1) if eu.any() else None
            row["panic_surge_months"] = int(pa.sum())
            row["panic_fwd_pct"] = round(float(np.expm1(y[pa].mean())) * 100, 1) if pa.any() else None
            half = len(x) // 2
            row["halves_rank_corr"] = [round(float(spearmanr(x[:half], y[:half]).statistic), 3), round(float(spearmanr(x[half:], y[half:]).statistic), 3)]
            # biggest surges, as episodes (one per 6 months)
            top_months = d["sg"].sort_values(ascending=False)
            eps, used = [], []
            for t, v in top_months.items():
                if all(abs((t - u).days) > 180 for u in used):
                    used.append(t)
                    eps.append({"month": f"{t:%Y-%m}", "surge": round(float(v), 2), "past12_pct": round(float(np.expm1(d.loc[t, 'past'])) * 100, 1),
                                "next12_pct": round(float(np.expm1(d.loc[t, 'fwd'])) * 100, 1)})
                if len(eps) >= 8:
                    break
            row["biggest_surges"] = eps
        out[f"{h}m"] = row
    return out


def main() -> None:
    g, sx = load()
    res = {"data": {"trends": [f"{g.index[0]:%Y-%m}", f"{g.index[-1]:%Y-%m}"], "sensex": [f"{sx.index[0]:%Y-%m}", f"{sx.index[-1]:%Y-%m}"]}, "terms": {}}
    for c in g.columns:
        res["terms"][c] = test_term(c, g[c].astype(float), sx)
    names = list(res["terms"])
    adj = holm([res["terms"][n]["12m"]["p"] for n in names])
    for n, a in zip(names, adj):
        res["terms"][n]["12m"]["p_holm"] = round(float(a), 3)
    now = {c: round(float(surge(g[c].astype(float)).iloc[-1]), 2) for c in g.columns}
    res["latest_surge_nov_2026"] = now
    OUT.write_text(json.dumps(res, indent=1))
    for n, v in res["terms"].items():
        r = v["12m"]
        print(f"{n:32s} 12m corr {r['rank_corr']:+.3f} p {r['p']:.3f} holm {r['p_holm']:.2f} | top fifth next12 {r['top_fifth_fwd_pct']:+.1f}% vs {r['other_fwd_pct']:+.1f}% "
              f"| crash20 {r['crash20_within_12m_top_fifth']}/{r['crash20_within_12m_other']} | euphoria {r['euphoria_surge_months']} {r['euphoria_fwd_pct']} panic {r['panic_surge_months']} {r['panic_fwd_pct']} | halves {r['halves_rank_corr']}"
              f" | 6m {v['6m']['rank_corr']:+.3f} p{v['6m']['p']:.3f} 24m {v['24m']['rank_corr']:+.3f} p{v['24m']['p']:.3f}")
    print("latest", now)


if __name__ == "__main__":
    main()
