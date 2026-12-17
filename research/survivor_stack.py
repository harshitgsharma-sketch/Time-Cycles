"""#4 The survivors, combined, after costs, dividends, cash yield and Indian tax. Pre-registered (H4.1-H4.5).

Components (exposure decided with information up to the previous close; fixed rules, no tuning):
  window     long from the close of monthly expiry to the close of the 3rd trading day of the next month, else cash
  tom        long from the close of trading day -2 to the close of day +3 of the next month, else cash
  valuation  monthly: 100% if Nifty P/B is in the cheapest 30% of its history so far, 50% if in the dearest 30%, 75%
             otherwise (fully invested until 60 months of P/B history exist)
  voltarget  daily: min(1, 15% / annualised 20-day realised vol)
  dollar     monthly: 50% if the dollar index rose more than 5% over 12 months, else 100%
  stack      window x valuation x voltarget (exposures multiplied, cap 1)  -- the pre-registered combination
  avg3       equal-weight average of the window, valuation and voltarget strategies' returns (secondary reading)
  day1       exploratory: long only on the day after monthly expiry (the candidate from research/EXPIRY_EXPERIMENT.md)

Index returns include dividends (Nifty dividend yield accrued daily while invested). Cash earns India's policy rate
minus 0.5%. Costs per unit of exposure traded: ETF buy 0.035%, sell 0.021%; futures variant: STT (0.01% to Sep 2024,
0.02% to Mar 2026, 0.05% from Apr 2026, sell side) + 0.01% a side.

    .venv/bin/python research/survivor_stack.py   -> research/out/survivor_stack.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402

RNG = np.random.default_rng(404)
N_BOOT = 3000


def window_exposure(days: pd.DatetimeIndex) -> np.ndarray:
    """Exposure held *during* day t (earning day t's return): days +1 after expiry .. 3rd trading day of next month."""
    n = len(days)
    ex = lab.nse_monthly_expiries(days)
    f, _ = lab.month_position(days)
    ym = days.to_period("M")
    m = np.zeros(n)
    for i in ex:
        j = i + 1
        while j < n and not (ym[j] != ym[i] and f[j] > 3):
            m[j] = 1
            j += 1
    return m


def tom_exposure(days: pd.DatetimeIndex) -> np.ndarray:
    f, l = lab.month_position(days)
    return ((l == -1) | (f <= 3)).astype(float)


def day1_exposure(days: pd.DatetimeIndex) -> np.ndarray:
    return lab.days_after(len(days), lab.nse_monthly_expiries(days), 1, 1).astype(float)


def monthly_to_daily(days: pd.DatetimeIndex, s: pd.Series) -> np.ndarray:
    """A monthly signal observed at month-end applies to every day of the *next* month."""
    s = s.copy()
    s.index = s.index.to_period("M") + 1
    return s.reindex(days.to_period("M")).values


def valuation_exposure(days: pd.DatetimeIndex, val: pd.DataFrame) -> np.ndarray:
    pb = val["pb"].dropna()
    pct = pd.Series([np.nan if i < 60 else float((pb.iloc[:i + 1] <= pb.iloc[i]).mean()) for i in range(len(pb))], index=pb.index)
    expo = pd.Series(np.where(pct.isna(), 1.0, np.where(pct <= 0.30, 1.0, np.where(pct >= 0.70, 0.5, 0.75))), index=pb.index)
    out = monthly_to_daily(days, expo)
    return np.where(np.isnan(out), 1.0, out)


def voltarget_exposure(r: np.ndarray) -> np.ndarray:
    s = pd.Series(r).rolling(20).std().shift(1).values * np.sqrt(252)
    e = np.minimum(1.0, 0.15 / s)
    return np.where(np.isfinite(e), e, 1.0)


def dollar_exposure(days: pd.DatetimeIndex) -> np.ndarray:
    dx = lab.close("DX-Y.NYB", "1990-01-01").resample("ME").last()
    ch = dx / dx.shift(12) - 1
    expo = pd.Series(np.where(ch > 0.05, 0.5, 1.0), index=ch.index)
    expo[ch.isna()] = 1.0
    out = monthly_to_daily(days, expo)
    return np.where(np.isnan(out), 1.0, out)


def daily_inputs(px: pd.Series, val: pd.DataFrame):
    r = px.pct_change().dropna()
    days = r.index
    dy = monthly_to_daily(days, val["dy"]) / 100  # % -> fraction, known at the previous month-end
    dy = np.where(np.isfinite(dy), dy, np.nanmean(dy))
    rate = lab.india_policy_rate()
    rate.index = rate.index + pd.offsets.MonthEnd(0)
    cash = monthly_to_daily(days, rate)
    cash = pd.Series(cash).ffill().bfill().values
    cash_d = (cash - 0.5) / 100 / 252
    tr = r.values + dy / 252  # total return while invested
    return days, r.values, tr, cash_d


def run(expo: np.ndarray, tr: np.ndarray, cash_d: np.ndarray, days: pd.DatetimeIndex, cost: str = "etf") -> dict:
    """Daily strategy return net of costs, plus turnover."""
    e = np.clip(expo, 0, 1)
    de = np.diff(np.concatenate([[0.0], e]))
    if cost == "etf":
        c = np.where(de > 0, de * 0.00035, -de * 0.00021)
    else:
        stt = np.where(days < pd.Timestamp("2024-10-01"), 0.0001, np.where(days < pd.Timestamp("2026-04-01"), 0.0002, 0.0005))
        c = np.where(de > 0, de * 0.0001, -de * (0.0001 + stt))
    ret = e * tr + (1 - e) * cash_d - c
    return {"ret": ret, "turnover_per_year": float(np.abs(de).sum() / (len(e) / 252)), "time_in": float(e.mean()),
            "cost_per_year": float(c.sum() / (len(e) / 252))}


def summary(ret: np.ndarray, cash_d: np.ndarray) -> dict:
    yrs = len(ret) / 252
    w = np.cumprod(1 + ret)
    return {"cagr": float(w[-1] ** (1 / yrs) - 1), "vol": float(ret.std() * np.sqrt(252)),
            "sharpe": lab.sharpe(ret, cash_d), "max_dd": lab.max_drawdown(ret), "terminal_x": float(w[-1])}


def sharpe_diff_boot(a: np.ndarray, b: np.ndarray, cash: np.ndarray) -> dict:
    """Paired stationary bootstrap (mean block 20 days) of Sharpe(a) - Sharpe(b)."""
    n = len(a)
    diffs = []
    for _ in range(N_BOOT):
        ix = lab.stationary_bootstrap_idx(n, 20, RNG)
        diffs.append(lab.sharpe(a[ix], cash[ix]) - lab.sharpe(b[ix], cash[ix]))
    diffs = np.array(diffs)
    obs = lab.sharpe(a, cash) - lab.sharpe(b, cash)
    # p: shift the bootstrap distribution to be centred on zero (null of no difference)
    p = float(np.mean(diffs - diffs.mean() >= obs))
    return {"diff": float(obs), "ci95": [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))], "p_one_sided": p}


def after_tax(days: pd.DatetimeIndex, expo: np.ndarray, r_price: np.ndarray, dy_d: np.ndarray, cash_d: np.ndarray,
              cost_ret: np.ndarray, hold: bool = False) -> float:
    """Terminal wealth (start 1) for an individual investor, Indian rules simplified:
    trading strategy: price gains while invested are short-term capital gains (15%, 20% from 23 Jul 2024), netted
    within each financial year (Apr-Mar), losses carried forward; dividends and liquid-fund interest taxed yearly at
    a 30% slab rate. Buy-and-hold: dividends at 30% yearly; one long-term capital gains bill at the end (12.5%)."""
    e = np.clip(expo, 0, 1)
    fy = np.where(days.month >= 4, days.year, days.year - 1)
    W = 1.0
    carry = 0.0
    basis_gain = 0.0
    for y in np.unique(fy):
        sel = fy == y
        cg, inc = 0.0, 0.0
        for t in np.where(sel)[0]:
            g = W * e[t] * r_price[t]
            dv = W * e[t] * dy_d[t]
            it = W * (1 - e[t]) * cash_d[t]
            c = W * cost_ret[t]
            W += g + dv + it - c
            cg += g - c  # trading costs deducted from gains (a simplification: STT is not deductible)
            inc += dv + it
        if hold:
            basis_gain += cg
            W -= 0.30 * inc
            continue
        stcg_rate = 0.20 if days[sel][-1] >= pd.Timestamp("2024-07-23") else 0.15
        net = cg + carry
        if net > 0:
            W -= stcg_rate * net
            carry = 0.0
        else:
            carry = net
        W -= 0.30 * inc
    if hold and basis_gain > 0:
        W -= 0.125 * basis_gain
    return float(W)


def analyse(px: pd.Series, name: str, val: pd.DataFrame) -> dict:
    days, rp, tr, cash = daily_inputs(px, val)
    dy_d = tr - rp
    comps = {"hold": np.ones(len(days)), "window": window_exposure(days), "tom": tom_exposure(days),
             "valuation": valuation_exposure(days, val), "voltarget": voltarget_exposure(rp),
             "dollar": dollar_exposure(days), "day1": day1_exposure(days)}
    comps["stack"] = np.clip(comps["window"] * comps["valuation"] * comps["voltarget"], 0, 1)
    runs = {k: run(v, tr, cash, days) for k, v in comps.items()}
    runs["avg3"] = {"ret": (runs["window"]["ret"] + runs["valuation"]["ret"] + runs["voltarget"]["ret"]) / 3,
                    "turnover_per_year": None, "time_in": None, "cost_per_year": None}
    fut = {k: run(comps[k], tr, cash, days, cost="futures") for k in ("window", "day1", "stack")}
    out = {"market": name, "from": f"{days[0]:%Y-%m-%d}", "to": f"{days[-1]:%Y-%m-%d}", "strategies": {}}
    for k, v in runs.items():
        out["strategies"][k] = {**summary(v["ret"], cash), "turnover_per_year": v["turnover_per_year"],
                                "time_in_market": v["time_in"], "cost_per_year": v["cost_per_year"]}
    for k, v in fut.items():
        out["strategies"][k + " (futures costs)"] = {**summary(v["ret"], cash), "cost_per_year": v["cost_per_year"]}
    # correlations between components' *excess over cash* returns while invested -> redundancy
    ex = pd.DataFrame({k: runs[k]["ret"] - cash for k in ("window", "tom", "valuation", "voltarget", "dollar", "day1")})
    out["correlations"] = ex.corr().round(3).to_dict()
    # H4.1 / H4.2 / H4.3
    out["H4_1_window_vs_hold"] = sharpe_diff_boot(runs["window"]["ret"], runs["hold"]["ret"], cash)
    s16 = days >= "2016-04-01"
    out["H4_2_window_vs_hold_2016"] = sharpe_diff_boot(runs["window"]["ret"][s16], runs["hold"]["ret"][s16], cash[s16])
    singles = {k: lab.sharpe(runs[k]["ret"], cash) for k in ("window", "valuation", "voltarget")}
    best = max(singles, key=singles.get)
    out["H4_3_stack_vs_best"] = {"best_single": best, **sharpe_diff_boot(runs["stack"]["ret"], runs[best]["ret"], cash)}
    out["H4_3_avg3_vs_best"] = {"best_single": best, **sharpe_diff_boot(runs["avg3"]["ret"], runs[best]["ret"], cash)}
    # H4.4 tax
    costs = {k: (comps[k] * tr + (1 - comps[k]) * cash - runs[k]["ret"]) for k in ("window", "hold", "day1", "tom")}
    tax = {}
    for k in ("window", "tom", "day1"):
        pre_s, pre_h = float(np.prod(1 + runs[k]["ret"])), float(np.prod(1 + runs["hold"]["ret"]))
        post_s = after_tax(days, comps[k], rp, dy_d, cash, costs[k])
        post_h = after_tax(days, comps["hold"], rp, dy_d, cash, costs["hold"], hold=True)
        tax[k] = {"pre_tax_strategy_x": pre_s, "pre_tax_hold_x": pre_h, "after_tax_strategy_x": post_s, "after_tax_hold_x": post_h,
                  "edge_pre_tax_cagr": (pre_s ** (252 / len(days)) - pre_h ** (252 / len(days))),
                  "edge_after_tax_cagr": (post_s ** (252 / len(days)) - post_h ** (252 / len(days)))}
        e0, e1 = tax[k]["edge_pre_tax_cagr"], tax[k]["edge_after_tax_cagr"]
        tax[k]["edge_shrink_share"] = float(1 - e1 / e0) if e0 > 0 else None
    out["H4_4_tax"] = tax
    # H4.5 deflated Sharpe for the best strategy (excess over cash, daily), against ~2,000 trials in the repo
    cand = {k: lab.sharpe(runs[k]["ret"], cash) for k in runs if k != "hold"}
    k_best = max(cand, key=cand.get)
    x = runs[k_best]["ret"] - cash
    sr_d = x.mean() / x.std(ddof=1)
    from scipy import stats as st
    out["H4_5_deflated"] = {"strategy": k_best, "sharpe_annual": cand[k_best],
                            "dsr": lab.deflated_sharpe(sr_d, len(x), float(st.skew(x)), float(st.kurtosis(x, fisher=False)),
                                                       2000, 1 / len(x)),
                            "note": "variance of trial Sharpes taken as 1/T (the null sampling variance)"}
    # yearly table for the page
    yr = pd.DataFrame({k: runs[k]["ret"] for k in ("hold", "window", "day1", "valuation", "voltarget", "stack")}, index=days)
    out["by_year_pct"] = ((1 + yr).groupby(yr.index.year).prod() - 1).mul(100).round(1).to_dict(orient="index")
    return out


def main() -> None:
    val = lab.monthly_valuation()
    res = {"sensex": analyse(lab.sensex()[lambda s: s.index >= "2000-06-01"], "Sensex", val),
           "nifty": analyse(lab.nifty(), "Nifty 50", val)}
    fam = {"H4.1 window vs hold (Sensex)": res["sensex"]["H4_1_window_vs_hold"]["p_one_sided"],
           "H4.1 window vs hold (Nifty)": res["nifty"]["H4_1_window_vs_hold"]["p_one_sided"],
           "H4.2 window vs hold since Apr 2016 (Sensex)": res["sensex"]["H4_2_window_vs_hold_2016"]["p_one_sided"],
           "H4.3 stack vs best single (Sensex)": res["sensex"]["H4_3_stack_vs_best"]["p_one_sided"]}
    adj = lab.holm(list(fam.values()))
    res["family"] = {k: {"p": v, "p_holm": a} for (k, v), a in zip(fam.items(), adj)}
    lab.save("survivor_stack", res)
    for mk, R in res.items():
        if mk == "family":
            continue
        print(f"\n{R['market']} {R['from']}..{R['to']}")
        for k, s in R["strategies"].items():
            print(f"  {k:28s} CAGR {s['cagr']*100:6.2f}%  vol {s['vol']*100:5.1f}%  Sharpe {s['sharpe']:+.2f}  maxDD {s['max_dd']*100:6.1f}%"
                  + (f"  in {s['time_in_market']*100:4.0f}%  cost {s['cost_per_year']*100:.2f}%/yr" if s.get("time_in_market") is not None else ""))
        for h in ("H4_1_window_vs_hold", "H4_2_window_vs_hold_2016", "H4_3_stack_vs_best", "H4_3_avg3_vs_best", "H4_5_deflated"):
            print(" ", h, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in R[h].items()})
        for k, t in R["H4_4_tax"].items():
            print("  tax", k, {a: round(b, 4) if isinstance(b, float) else b for a, b in t.items()})
        print("  corr", {k: v for k, v in R["correlations"]["window"].items()})
    print("\nfamily", res["family"])


if __name__ == "__main__":
    main()
