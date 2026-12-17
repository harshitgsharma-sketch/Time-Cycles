"""#9 Single stocks and the results-season clock. Pre-registered (H9.1-H9.4).

Data: current Nifty 200 stocks, daily (Yahoo, 2010-) and NSE's own quarterly-results filing times
(research/events/nse_results.csv: symbol, quarter_end, filed, hour).
Day 0 is the first session that can react: the filing day if filed before 15:00, otherwise the next session. Filing can
lag the press release by a few hours, so the reaction is measured over days -1..+1 and the drift starts at the close of
day +1. Returns are market-adjusted (minus the equal-weighted average of all stocks trading that day).

    .venv/bin/python research/fetch_stocks.py && .venv/bin/python research/stocks_results.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402
from fetch_nifty200 import panel  # noqa: E402

RNG = np.random.default_rng(909)
START = "2010-06-01"
DRIFT = 60


def load():
    P = panel()
    cl = P["close"]
    nifty_days = lab.close("^NSEI", "2009-06-01").index
    cl = cl[cl.index.isin(nifty_days)]
    r = np.log(cl).diff()
    r = r.where(r.abs() < 0.5)  # unadjusted corporate actions show up as >50% one-day moves
    vol = P["volume"].reindex(cl.index)
    adj = r.sub(r.mean(axis=1), axis=0)
    ev = pd.read_csv(Path(__file__).resolve().parent / "events" / "nse_results.csv", parse_dates=["quarter_end", "filed"])
    days = cl.index
    pos = np.where(ev["hour"] < 15, days.searchsorted(ev["filed"], "left"), days.searchsorted(ev["filed"], "right"))
    ev["pos"] = pos
    ev = ev[(ev["pos"] > 5) & (ev["pos"] < len(days) - 3) & ev["symbol"].isin(cl.columns)].copy()
    ev["industry"] = ev["symbol"].map(P["industry"])
    ev["season"] = ev["quarter_end"].dt.to_period("Q").astype(str)
    A = adj.values
    ci = {s: i for i, s in enumerate(cl.columns)}
    ev["col"] = ev["symbol"].map(ci)
    ev["reaction"] = [A[p - 1:p + 2, c].sum() if np.isfinite(A[p - 1:p + 2, c]).all() else np.nan for p, c in zip(ev["pos"], ev["col"])]
    ev = ev.dropna(subset=["reaction"]).sort_values(["pos", "symbol"]).reset_index(drop=True)
    return cl, r, adj, vol, ev


def check_dates(vol, adj, ev) -> dict:
    """Do volume and volatility peak on day 0? (validates the filing times)"""
    base = vol.rolling(60, min_periods=30).median().shift(5)
    V = (vol / base).values
    R = adj.abs().values / adj.abs().rolling(60, min_periods=30).mean().shift(5).values
    out = {}
    for k in range(-5, 6):
        p = ev["pos"].values + k
        ok = p < len(V)
        out[k] = {"volume_x": float(np.nanmedian(V[p[ok], ev["col"].values[ok]])), "move_x": float(np.nanmean(R[p[ok], ev["col"].values[ok]]))}
    return out


def h91(adj, ev) -> dict:
    A = adj.fillna(0).values
    n = len(A)
    seasons = sorted(ev["season"].unique())
    q = pd.Series(np.nan, index=ev.index)
    for a, b in zip(seasons[:-1], seasons[1:]):  # breakpoints come from the previous season: no look-ahead
        prev = ev.loc[ev["season"] == a, "reaction"]
        if len(prev) < 40:
            continue
        cuts = np.quantile(prev, [.2, .4, .6, .8])
        m = ev["season"] == b
        q[m] = np.searchsorted(cuts, ev.loc[m, "reaction"])
    ev = ev.assign(q=q).dropna(subset=["q"])
    # event-time path by quintile
    full = ev[ev["pos"] + 1 + DRIFT < n]
    path = {}
    for k in range(5):
        e = full[full["q"] == k]
        M = np.array([A[p + 2:p + 2 + DRIFT, c] for p, c in zip(e["pos"], e["col"])])
        path[k] = (np.cumsum(M, axis=1).mean(axis=0) * 100)
    car = np.array([A[p + 2:p + 2 + DRIFT, c].sum() for p, c in zip(full["pos"], full["col"])])
    full = full.assign(car=car)
    # calendar-time long-short portfolio
    W = {0: np.zeros_like(A), 4: np.zeros_like(A)}
    for k in (0, 4):
        for p, c in zip(ev.loc[ev["q"] == k, "pos"], ev.loc[ev["q"] == k, "col"]):
            W[k][p + 2:p + 2 + DRIFT, c] = 1
    cnt = {k: W[k].sum(1) for k in W}
    ok = (cnt[0] >= 5) & (cnt[4] >= 5)
    ls = (W[4] * A).sum(1)[ok] / cnt[4][ok] - (W[0] * A).sum(1)[ok] / cnt[0][ok]
    d = adj.index[ok]
    fit = lab.ols_nw(ls * 1e4, np.ones((len(ls), 1)), ["ls"], lags=20)
    mid = d[len(d) // 2]
    h = [float(ls[d < mid].mean() * 1e4), float(ls[d >= mid].mean() * 1e4)]
    by = full[full["q"].isin([0, 4])].groupby(["season", "q"])["car"].mean().unstack().dropna()
    sp = (by[4] - by[0]).values * 100
    boot = np.array([sp[RNG.integers(0, len(sp), len(sp))].mean() for _ in range(5000)])
    dec = {"first_half_seasons": float(sp[:len(sp) // 2].mean()), "second_half_seasons": float(sp[len(sp) // 2:].mean())}
    return {"events": int(len(ev)), "seasons": int(ev["season"].nunique()), "calendar_time": fit, "halves_bp_day": h, "split": f"{mid:%Y-%m}",
            "spread_60d_pct": float(sp.mean()), "spread_ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
            "boot_p_one_sided": float((np.sum(boot <= 0) + 1) / 5001), "season_halves": dec,
            "seasons_positive": float(np.mean(sp > 0)), "mean_reaction_by_quintile": (full.groupby("q")["reaction"].mean() * 100).tolist(),
            "path_pct": {str(k): [round(float(x), 3) for x in v] for k, v in path.items()},
            "by_season": {s: round(float(x), 2) for s, x in zip(by.index, sp)}}


def survivorship(adj, ev) -> dict:
    """Exploratory. Today's Nifty 200 was chosen partly because these stocks rose, so a stock's own winning streak can look
    like drift. Re-run H9.1 (a) after removing each stock's own whole-period average, and (b) on stocks already trading at the
    start of the sample. (Removing the average of each calendar year is not valid: the results reaction is part of that
    average, so strong reactions would mechanically get weak drift.)"""
    out = {}
    old = [c for c in adj.columns if adj[c].first_valid_index() <= pd.Timestamp("2010-06-30")]
    b = h91(adj, ev[ev["symbol"].isin(old)].reset_index(drop=True))
    full = h91(adj - adj.mean(), ev)
    for tag, x in (("minus each stock's whole-period average", full), (f"{len(old)} stocks listed since 2010", b)):
        out[tag] = {"calendar_time": x["calendar_time"]["coef"]["ls"], "halves_bp_day": x["halves_bp_day"], "spread_60d_pct": x["spread_60d_pct"], "boot_p": x["boot_p_one_sided"]}
    return out


def h92(adj, ev) -> dict:
    A = adj.values
    n = len(A)
    out = {}
    for tag, lo, hi in (("week (-2..+2)", -2, 2), ("3 days (-1..+1)", -1, 1), ("run-up (-5..-2)", -5, -2), ("earlier (-10..-6)", -10, -6), ("after (+2..+6)", 2, 6)):
        W = np.zeros(A.shape, bool)
        for p, c in zip(ev["pos"], ev["col"]):
            W[max(0, p + lo):min(n, p + hi + 1), c] = True
        W &= np.isfinite(A)
        # each stock minus its own average on other days, so a stock's own long-run drift can't count
        own = np.array([np.nanmean(np.where(W[:, j], np.nan, A[:, j])) if np.isfinite(A[:, j]).any() else np.nan for j in range(A.shape[1])])
        E = A - own
        cnt = W.sum(1)
        ok = cnt >= 3
        x = np.where(W, np.nan_to_num(E), 0).sum(1)[ok] / cnt[ok] * 1e4
        d = adj.index[ok]
        mid = d[len(d) // 2]
        out[tag] = {"fit": lab.ols_nw(x, np.ones((len(x), 1)), ["excess"], lags=10), "days": int(ok.sum()),
                    "halves_bp_day": [float(x[d < mid].mean()), float(x[d >= mid].mean())]}
    return out


def h93(ev) -> dict:
    """Early third of reporters in an industry-season vs those whose window opens after all the early windows close."""
    rows = []
    for (s, ind), g in ev.groupby(["season", "industry"]):
        if len(g) < 6:
            continue
        k = max(2, len(g) // 3)
        early = g.iloc[:k]
        late = g[g["pos"] - 1 > early["pos"].max() + 1]
        if len(late) < 2:
            continue
        rows.append({"season": s, "industry": ind, "early": early["reaction"].mean(), "late": late["reaction"].mean(), "n": len(g)})
    d = pd.DataFrame(rows)
    d["e"], d["l"] = d["early"] - d.groupby("season")["early"].transform("mean"), d["late"] - d.groupby("season")["late"].transform("mean")
    rho = float(d["early"].corr(d["late"], method="spearman"))
    groups = [g.index.values for _, g in d.groupby("season")]
    E, L = d["early"].values, d["late"].rank().values
    null = []
    for _ in range(5000):
        x = E.copy()
        for g in groups:
            x[g] = RNG.permutation(x[g])
        null.append(np.corrcoef(pd.Series(x).rank(), L)[0, 1])
    ss = sorted(d["season"].unique())
    half = d["season"] < ss[len(ss) // 2]
    return {"industry_seasons": len(d), "spearman": rho, "p": lab.perm_p(rho, np.array(null), "greater"),
            "within_season_spearman": float(d["e"].corr(d["l"], method="spearman")),
            "halves": [float(d[half]["early"].corr(d[half]["late"], method="spearman")), float(d[~half]["early"].corr(d[~half]["late"], method="spearman"))]}


def h94(r, adj, n_sim: int = 5000) -> dict:
    """Largest spectral peak (2 months - 4 years) of weekly returns over an AR(1) fit, vs AR(1) series with the stock's own
    resampled shocks. BH at 10% across stocks."""
    def peak(x, per):
        x = x - x.mean(-1, keepdims=True)
        phi = (x[..., 1:] * x[..., :-1]).sum(-1) / (x ** 2).sum(-1)
        T = x.shape[-1]
        f = np.fft.rfftfreq(T)
        pw = np.abs(np.fft.rfft(x)) ** 2 / T
        s2 = (x ** 2).mean(-1) * (1 - phi ** 2)
        ar = s2[..., None] / (1 - 2 * phi[..., None] * np.cos(2 * np.pi * f) + phi[..., None] ** 2)
        ratio = np.where((f >= 1 / 208) & (f <= 1 / 8.7), pw / ar, 0)
        return ratio.max(-1), (1 / f[np.argmax(ratio, -1)] / 52.18 if per else None)

    res = {}
    for tag, src in (("raw returns", r), ("market-adjusted", adj)):
        w = src.resample("W-FRI").sum(min_count=1)
        rows = []
        for s in w.columns:
            x = w[s].dropna().values
            if len(x) < 52 * 8:
                continue
            st, per = peak(x[None, :], True)
            z = x - x.mean()
            phi = (z[1:] * z[:-1]).sum() / (z ** 2).sum()
            e = z[1:] - phi * z[:-1]
            sim = e[RNG.integers(0, len(e), (n_sim, len(x)))]
            from scipy.signal import lfilter
            sim = lfilter([1], [1, -phi], sim, axis=1)
            nl, _ = peak(sim, False)
            rows.append({"symbol": s, "p": float((np.sum(nl >= st[0]) + 1) / (n_sim + 1)), "period_years": float(per[0]), "ratio": float(st[0])})
        d = pd.DataFrame(rows).sort_values("p")
        keep, _ = lab.bh(d["p"].values, 0.10)
        res[tag] = {"stocks": len(d), "p_below_05": int((d["p"] < 0.05).sum()), "expected_by_luck": round(0.05 * len(d), 1),
                    "survive_bh_10pct": int(np.sum(keep)), "top": d.head(8).round(4).to_dict("records")}
    return res


def main() -> None:
    cl, r, adj, vol, ev = load()
    res = {"stocks": int(cl.shape[1]), "events": int(len(ev)), "from": f"{ev['filed'].min():%Y-%m-%d}", "to": f"{ev['filed'].max():%Y-%m-%d}",
           "after_hours_share": float((ev["hour"] >= 15).mean()), "median_days_after_quarter": float((ev["filed"] - ev["quarter_end"]).dt.days.median())}
    print(res)
    res["date_check"] = check_dates(vol, adj, ev)
    print({k: (round(v["volume_x"], 2), round(v["move_x"], 2)) for k, v in res["date_check"].items()})
    res["H9_1"] = h91(adj, ev)
    print("H9.1", json.dumps({k: v for k, v in res["H9_1"].items() if k not in ("path_pct", "by_season")}, default=float))
    res["H9_1_survivorship"] = survivorship(adj, ev)
    print("H9.1 survivorship", json.dumps(res["H9_1_survivorship"], indent=1, default=float))
    res["H9_2"] = h92(adj, ev)
    print("H9.2", json.dumps(res["H9_2"], default=float))
    res["H9_3"] = h93(ev)
    print("H9.3", res["H9_3"])
    res["H9_4"] = h94(r, adj)
    print("H9.4", json.dumps(res["H9_4"], indent=0))
    lab.save("stocks_results", res)


if __name__ == "__main__":
    main()
