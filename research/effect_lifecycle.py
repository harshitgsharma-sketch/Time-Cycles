"""#3 The life cycle of effects: do Indian market anomalies shrink, and do they break at known structural events?
Pre-registered in research/PREREGISTRATION.md (H3.1-H3.5).

Effects (Sensex daily, Jul 1997-, primary; yearly and monthly series):
  turn of month (last day + first 3)   day after monthly expiry      Monday, Wednesday
  lag-1 daily autocorrelation           S&P 500 -> next Indian day (close-to-close, overnight gap, open-to-close)
  12-1 month time-series momentum       pre-Budget run-up (5 days)    expiry-day move size (|z| vs GARCH)

    .venv/bin/python research/effect_lifecycle.py   -> research/out/effect_lifecycle.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402
import flows_calendar as F  # noqa: E402

RNG = np.random.default_rng(303)
EVENTS = {"SIP boom (Apr 2016)": 2016.25, "Nifty weekly options (Feb 2019)": 2019.1,
          "Retail F&O surge (mid 2020)": 2020.5, "SEBI F&O curbs (Nov 2024)": 2024.9}


def yearly_effects(d: pd.DataFrame, sp: pd.Series) -> pd.DataFrame:
    """One row per calendar year, one column per effect (bp/day or a coefficient)."""
    r = np.log(d["close"]).diff()
    days = d.index
    n = len(days)
    y = r.values * 1e4
    f, l = lab.month_position(days)
    tom = (l == -1) | (f <= 3)
    ex = lab.nse_monthly_expiries(days)
    e1 = lab.days_after(n, ex, 1, 1)
    wd = days.weekday
    # S&P: the US session that closed before this Indian session (US date t-1 or earlier)
    spr = np.log(sp).diff().dropna()
    sp_prev = spr.reindex(days - pd.Timedelta(days=1), method="ffill").values * 1e4
    gap = np.log(d["open"] / d["close"].shift(1)).values * 1e4
    o2c = np.log(d["close"] / d["open"]).values * 1e4
    # expiry-day size
    rr = r.dropna()
    h = lab.garch_walk_forward(rr).reindex(days)
    z = np.abs(y / 100) / np.sqrt(h.values)
    exd = lab.days_after(n, ex, 0, 0)
    # budget
    bud = np.zeros(n, bool)
    for b in F.BUDGETS:
        i = lab.on_or_after(days, b)
        if 0 < i < n:
            bud[max(0, i - 5):i] = True

    rows = []
    for yr in sorted(set(days.year)):
        s = (days.year == yr) & np.isfinite(y)
        if s.sum() < 150:
            continue
        row = {"year": yr}
        row["Turn of month"] = y[s & tom].mean() - y[s & ~tom].mean()
        if yr >= 2001:
            row["Day after expiry"] = y[s & e1].mean() - y[s & ~e1].mean()
        row["Monday"] = y[s & (wd == 0)].mean() - y[s & (wd != 0)].mean()
        row["Wednesday"] = y[s & (wd == 2)].mean() - y[s & (wd != 2)].mean()
        ys = y[s]
        row["Lag-1 autocorrelation"] = float(np.corrcoef(ys[1:], ys[:-1])[0, 1])
        ok = s & np.isfinite(sp_prev)
        row["S&P lead, close-to-close"] = float(np.polyfit(sp_prev[ok], y[ok], 1)[0])
        ok2 = ok & np.isfinite(gap) & np.isfinite(o2c) & (np.abs(gap) > 0)
        if ok2.sum() > 150:
            row["S&P lead, overnight gap"] = float(np.polyfit(sp_prev[ok2], gap[ok2], 1)[0])
            row["S&P lead, open-to-close"] = float(np.polyfit(sp_prev[ok2], o2c[ok2], 1)[0])
        if (s & bud).any():
            row["Pre-Budget run-up"] = y[s & bud].mean() - y[s & ~bud].mean()
        zz = z[s]
        if np.isfinite(zz).sum() > 150 and (s & exd & np.isfinite(z)).any():
            row["Expiry-day move size"] = float(np.nanmean(z[s & exd]) / np.nanmean(z[s & ~exd]) - 1)
        rows.append(row)
    Y = pd.DataFrame(rows).set_index("year")
    # time-series momentum: sign of the past 12-1 month return x next month's return (rolling, yearly mean)
    m = d["close"].resample("ME").last()
    mr = np.log(m).diff()
    sig = np.sign(np.log(m.shift(1) / m.shift(12)))
    tsm = (sig * mr * 1e4).dropna()
    Y["Time-series momentum"] = tsm.groupby(tsm.index.year).mean().reindex(Y.index)
    return Y


def monthly_series(d: pd.DataFrame) -> pd.DataFrame:
    """Monthly effect series for change-point search on the two calendar effects with most data."""
    r = np.log(d["close"]).diff()
    days = d.index
    y = r.values * 1e4
    f, l = lab.month_position(days)
    tom = (l == -1) | (f <= 3)
    e1 = lab.days_after(len(days), lab.nse_monthly_expiries(days), 1, 1)
    ym = days.to_period("M")
    df = pd.DataFrame({"y": y, "tom": tom, "e1": e1, "ym": ym}, index=days).dropna()
    out = {}
    for p, g in df.groupby("ym"):
        o = {}
        if g["tom"].any() and (~g["tom"]).any():
            o["Turn of month"] = g.loc[g["tom"], "y"].mean() - g.loc[~g["tom"], "y"].mean()
        if g["e1"].any():
            o["Day after expiry"] = g.loc[g["e1"], "y"].mean() - g.loc[~g["e1"], "y"].mean()
        out[p] = o
    M = pd.DataFrame(out).T
    M.index = M.index.to_timestamp()
    return M


def trend(series: pd.Series) -> dict:
    s = series.dropna()
    t = s.index.values.astype(float)
    fit = lab.ols_nw(s.values, np.column_stack([np.ones(len(s)), t - t.mean()]), ["const", "slope_per_year"], lags=2)
    return {"slope": fit["coef"]["slope_per_year"]["b"], "se": fit["coef"]["slope_per_year"]["se"],
            "p": fit["coef"]["slope_per_year"]["p"], "n": len(s), "mean": float(s.mean())}


def half_life(series: pd.Series, sign: float) -> dict:
    """Fit aligned effect = A * exp(-(t - t0)/tau) + c? Keep it simple and robust: A * exp(-k (t - t0)), k >= 0."""
    s = series.dropna() * sign
    t = s.index.values.astype(float) - s.index.values[0]
    if len(s) < 8:
        return {}

    def loss(th):
        A, k = th
        return np.sum((s.values - A * np.exp(-k * t)) ** 2)

    res = optimize.minimize(loss, [max(s.values[:5].mean(), 1e-3), 0.05], bounds=[(None, None), (0, 2)])
    A, k = res.x
    return {"A": float(A), "k_per_year": float(k), "half_life_years": float(np.log(2) / k) if k > 1e-4 else None}


def change_point(x: pd.Series, min_seg: int = 24) -> dict:
    """Single mean-shift change point: maximise the between-segment t statistic; significance by permuting blocks of
    12 months (keeps short-range dependence)."""
    s = x.dropna()
    v = s.values
    n = len(v)

    def best(vv):
        bt, bi = 0.0, None
        for i in range(min_seg, n - min_seg):
            a, b = vv[:i], vv[i:]
            t = abs(a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
            if t > bt:
                bt, bi = t, i
        return bt, bi

    t0, i0 = best(v)
    blocks = [v[i:i + 12] for i in range(0, n, 12)]
    null = []
    for _ in range(500):
        vv = np.concatenate([blocks[j] for j in RNG.permutation(len(blocks))])
        null.append(best(vv)[0])
    when = s.index[i0]
    frac = when.year + (when.month - 1) / 12
    return {"break": f"{when:%Y-%m}", "break_year_frac": round(frac, 2), "t": round(t0, 2),
            "p": lab.perm_p(t0, np.array(null), "greater"),
            "before_bp": round(float(v[:i0].mean()), 1), "after_bp": round(float(v[i0:].mean()), 1),
            "nearest_event": min(EVENTS, key=lambda e: abs(EVENTS[e] - frac)),
            "years_from_event": round(min(abs(EVENTS[e] - frac) for e in EVENTS), 2)}


def event_null(fracs: list[float], lo: float, hi: float, tol: float = 0.5, n: int = 20000) -> dict:
    """How often would uniformly placed break dates land within `tol` years of an event as often as observed?"""
    ev = np.array(list(EVENTS.values()))
    hit = sum(np.min(np.abs(ev - f)) <= tol for f in fracs)
    sims = RNG.uniform(lo, hi, size=(n, len(fracs)))
    sh = (np.min(np.abs(sims[:, :, None] - ev[None, None, :]), axis=2) <= tol).sum(axis=1)
    return {"hits": int(hit), "of": len(fracs), "p": float(np.mean(sh >= hit))}


def oi_link(d: pd.DataFrame) -> dict:
    """H3.5 exploratory: monthly day-after-expiry excess vs log total index-derivatives open interest (2012-)."""
    oi = pd.read_csv(lab.DATA / "nse_participant_oi.csv", parse_dates=["date"])
    num = [c for c in oi.columns if c not in ("date", "party")]
    oi[num] = oi[num].apply(pd.to_numeric, errors="coerce")
    tot = oi.groupby("date")[num].sum().reset_index()
    tot = tot.set_index("date")
    cols = [c for c in tot.columns if c.startswith("fut_idx") or c.startswith("opt_idx")]
    s = tot[cols].sum(axis=1).replace(0, np.nan).dropna().resample("ME").mean().dropna()
    M = monthly_series(d)
    M.index = M.index + pd.offsets.MonthEnd(0)
    j = pd.concat([M["Day after expiry"], np.log(s).rename("log_oi")], axis=1).dropna()
    t = np.arange(len(j))
    fit = lab.ols_nw(j["Day after expiry"].values, np.column_stack([np.ones(len(j)), j["log_oi"].values, t]),
                     ["const", "log_oi", "trend"])
    return {"months": len(j), "coef_log_oi": fit["coef"]["log_oi"], "oi_growth_x": float(np.exp(j["log_oi"].iloc[-12:].mean() - j["log_oi"].iloc[:12].mean()))}


def main() -> None:
    d = lab.ohlcv("^BSESN", "1997-07-01")
    sp = lab.close("^GSPC", "1990-01-01")
    Y = yearly_effects(d, sp)
    M = monthly_series(d)

    # sign each effect points to in the first half (what an investor would have 'learned')
    first = Y[Y.index <= 2011].mean()
    res = {"yearly": Y.round(3).reset_index().to_dict(orient="list"), "effects": {}}
    stdz = []
    for c in Y.columns:
        s = Y[c].dropna()
        sign = float(np.sign(first[c])) if np.isfinite(first[c]) and first[c] != 0 else 1.0
        aligned = s * sign
        sd = aligned.std(ddof=1)
        z = (aligned - 0) / sd
        stdz.append(pd.DataFrame({"effect": c, "year": z.index, "z": z.values}))
        res["effects"][c] = {"first_half_sign": sign, "first_half_mean": float(Y.loc[Y.index <= 2011, c].mean()),
                             "second_half_mean": float(Y.loc[Y.index > 2011, c].mean()),
                             "trend_aligned": trend(aligned), "half_life": half_life(s, sign)}
    # H3.1 pooled: standardised aligned effect on year, effect fixed effects, cluster bootstrap by year
    P = pd.concat(stdz)
    P = P[~P["effect"].isin(["Lag-1 autocorrelation"])]  # H3.2 tests it separately
    P["zd"] = P["z"] - P.groupby("effect")["z"].transform("mean")
    P["td"] = P["year"] - P.groupby("effect")["year"].transform("mean")
    slope = float((P["zd"] * P["td"]).sum() / (P["td"] ** 2).sum())
    yrs = P["year"].unique()
    boot = []
    for _ in range(5000):
        pick = RNG.choice(yrs, len(yrs), replace=True)
        Q = pd.concat([P[P["year"] == yy] for yy in pick])
        Q = Q.assign(zd=Q["z"] - Q.groupby("effect")["z"].transform("mean"), td=Q["year"] - Q.groupby("effect")["year"].transform("mean"))
        den = (Q["td"] ** 2).sum()
        if den > 0:
            boot.append(float((Q["zd"] * Q["td"]).sum() / den))
    boot = np.array(boot)
    loo = {}
    for c in P["effect"].unique():
        Q = P[P["effect"] != c]
        loo[c] = float((Q["zd"] * Q["td"]).sum() / (Q["td"] ** 2).sum())
    res["H3_1_leave_one_out"] = loo
    res["H3_1_pooled"] = {"slope_sd_per_year": slope, "ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                          "p_one_sided": float(np.mean(boot >= 0)), "effects": int(P["effect"].nunique()),
                          "per_decade": slope * 10}
    # H3.2 autocorrelation trend
    res["H3_2_autocorr"] = trend(Y["Lag-1 autocorrelation"])
    res["H3_2_autocorr"]["p_one_sided"] = res["H3_2_autocorr"]["p"] / 2 if res["H3_2_autocorr"]["slope"] < 0 else 1 - res["H3_2_autocorr"]["p"] / 2
    # H3.3 open-to-close lead
    oc = Y["S&P lead, open-to-close"].dropna()
    res["H3_3_open_to_close"] = {"trend": trend(oc), "min": float(oc.min()), "max": float(oc.max()),
                                 "within_pm_0_02": bool((oc.abs() <= 0.02).all()), "mean": float(oc.mean()),
                                 "gap_mean": float(Y["S&P lead, overnight gap"].mean())}
    # H3.4 change points (monthly for the two calendar effects, yearly for the rest)
    cps = {}
    for c in ("Turn of month", "Day after expiry"):
        cps[c] = change_point(M[c])
    for c in ("Lag-1 autocorrelation", "S&P lead, close-to-close", "S&P lead, overnight gap", "Monday", "Wednesday"):
        s = Y[c].dropna()
        s.index = pd.to_datetime([f"{yy}-07-01" for yy in s.index])
        cps[c] = change_point(s, min_seg=4)
    sig = [v["break_year_frac"] for v in cps.values() if v["p"] < 0.10]
    res["H3_4_change_points"] = {"by_effect": cps,
                                 "event_match_all": event_null([v["break_year_frac"] for v in cps.values()], 2001, 2025),
                                 "event_match_significant_only": event_null(sig, 2001, 2025) if sig else None}
    res["H3_5_oi"] = oi_link(d)
    lab.save("effect_lifecycle", res)

    print(Y.round(2).to_string())
    for c, e in res["effects"].items():
        t = e["trend_aligned"]
        print(f"{c:28s} 1st {e['first_half_mean']:+8.3f} 2nd {e['second_half_mean']:+8.3f}  aligned slope {t['slope']:+.3f}/yr p {t['p']:.3f}  half-life {e['half_life'].get('half_life_years')}")
    print("H3.1", res["H3_1_pooled"])
    print("H3.1 leave-one-out", {k: round(v, 4) for k, v in res["H3_1_leave_one_out"].items()})
    print("H3.2", res["H3_2_autocorr"])
    print("H3.3", res["H3_3_open_to_close"])
    for c, v in cps.items():
        print("H3.4", c, v)
    print("H3.4 event match", res["H3_4_change_points"]["event_match_all"], res["H3_4_change_points"]["event_match_significant_only"])
    print("H3.5", res["H3_5_oi"])


if __name__ == "__main__":
    main()
