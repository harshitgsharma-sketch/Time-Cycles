"""#11 Replication: do the site's surviving claims show up in 15 more markets? Pre-registered in
research/PREREGISTRATION.md (#11, written before this script existed). Index prices only (Yahoo).

    .venv/bin/python research/replication.py   -> research/out/replication.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402
import fade_check  # noqa: E402
import world_twins as W  # noqa: E402
from cycles.stats import band_strength, group_test, spectral_test  # noqa: E402

EV = Path(__file__).resolve().parent / "events"
MARKETS = [  # symbol, name, local monthly expiry rule (lab.world_expiry), in the Americas?
    ("^BVSP", "Brazil", "br", True), ("^MXX", "Mexico", "3fri", True), ("^JKSE", "Indonesia", "none", False),
    ("^KS11", "Korea", "2thu", False), ("^TWII", "Taiwan", "3wed", False), ("^J203.JO", "South Africa", "none", False),
    ("^KLSE", "Malaysia", "none", False), ("XU100.IS", "Turkey", "none", False), ("^TA125.TA", "Israel", "none", False),
    ("^HSI", "Hong Kong", "hk", False), ("000001.SS", "China", "none", False), ("^N225", "Japan", "2fri", False),
    ("^STI", "Singapore", "none", False), ("^AXJO", "Australia", "3thu", False), ("^GSPTSE", "Canada", "3fri", True),
]
CLAIMS = {  # id: (site claim, claimed direction: +1 / -1 / 0 for non-directional)
    "R1": ("r-tom-world", "Turn of the month", +1),
    "R2": ("r-dayafter", "Day after monthly expiry", +1),
    "R3": ("r-expiry", "Expiry window (day after expiry to 3rd trading day)", +1),
    "R4": ("r-qend", "Quarter-end dressing (last 5 days)", +1),
    "R5": ("r-halloween", "Halloween: Nov-Apr beats May-Oct", +1),
    "R6": ("a5-months", "Some calendar months are reliably better", 0),
    "R7": ("r-gann7", "Years ending in 7 are bear years", -1),
    "R8": ("a5-20w-us", "Hurst 20-week cycle", 0),
    "R9": ("a5-54m-us", "Hurst 54-month cycle", 0),
    "R10": ("r-fade", "Timing effects fade (turn of the month)", -1),
    "R11": ("r-voldays", "The day after a Fed decision brings bigger moves", +1),
    "R12": ("r-dollar", "A strong dollar hurts local stocks", -1),
}
N_SUR = 1000


def one_sided(b: float, p_two: float, direction: int) -> float:
    return p_two / 2 if np.sign(b) == direction else 1 - p_two / 2


def _ols(y, x, direction, lags=None) -> dict:
    n = len(y)
    c = lab.ols_nw(y, np.column_stack([np.ones(n), x]), ["const", "x"], lags=lags)["coef"]["x"]
    return {"effect": c["b"], "se": c["se"], "p": one_sided(c["b"], c["p"], direction)}


def _ols_ctrl(y, x, ctrl, direction) -> dict:
    n = len(y)
    c = lab.ols_nw(y, np.column_stack([np.ones(n), x, ctrl]), ["const", "x", "ctrl"])["coef"]["x"]
    return {"effect": c["b"], "se": c["se"], "p": one_sided(c["b"], c["p"], direction)}


def market(sym: str, name: str, rule: str, americas: bool, dxy: pd.Series, fomc: list[pd.Timestamp]) -> dict:
    px = lab.close(sym, "1993-01-01")
    r = W.clean_returns(px)
    days = r.index
    y = r.values * 1e4
    n = len(days)
    f, l = lab.month_position(days)
    tom = ((l == -1) | (f <= 3)).astype(float)
    out = {"name": name, "symbol": sym, "from": f"{days[0]:%Y-%m-%d}", "to": f"{days[-1]:%Y-%m-%d}", "days": n, "tests": {}}
    T = out["tests"]
    T["R1"] = _ols(y, tom, +1)
    if rule != "none":
        ex = [i for i in lab.world_expiry(days, rule) if i + 1 < n]
        after = np.zeros(n)
        after[[i + 1 for i in ex]] = 1
        T["R2"] = _ols_ctrl(y, after, tom, +1)
        win = np.zeros(n)
        for i in ex:
            nxt = np.where(days.to_period("M") == days[i].to_period("M") + 1)[0]
            if len(nxt) >= 3:
                win[i + 1:nxt[2] + 1] = 1
        T["R3"] = _ols(y, win, +1)
        T["R3_exploratory_tom_controlled"] = _ols_ctrl(y, win, tom, +1)  # not pre-registered: the window contains turn-of-month days
    q = days.to_period("Q")
    last5 = np.zeros(n)
    for p in np.unique(q):
        idx = np.where(q == p)[0]
        if len(idx) >= 5 and p < q[-1]:
            last5[idx[-5:]] = 1
    T["R4"] = _ols(y, last5, +1)
    m = np.log(px[px.index >= days[0]].resample("ME").last()).diff().dropna() * 100
    m = m[np.abs(m) < 60]
    T["R5"] = _ols(m.values, m.index.month.isin([11, 12, 1, 2, 3, 4]).astype(float), +1)
    T["R6"] = {"p": group_test(m.values, m.index.month.values, n=3000)}
    a = np.log(px[px.index >= days[0]].resample("YE").last()).diff().dropna() * 100
    a = a[a.index.year < pd.Timestamp.now().year]
    T["R7"] = _ols(a.values, (a.index.year % 10 == 7).astype(float), -1, lags=0) if (a.index.year % 10 == 7).sum() >= 2 else {"skipped": "fewer than 2 years ending in 7"}
    wk = np.log(px[px.index >= days[0]].resample("W-FRI").last().dropna())
    res = spectral_test(wk.values, "rw", n_sur=N_SUR, min_period=8, seed=1111)
    for cid, (lo, hi) in (("R8", (18, 22)), ("R9", (48 * 52 / 12, 60 * 52 / 12))):
        s = band_strength(res, lo, hi)
        T[cid] = {"strength": s, "bar": res["family"], "beats": bool(s > res["family"])} if np.isfinite(s) else {"skipped": "series too short for this band"}
    yr = pd.DataFrame({"y": y, "t": tom}, index=days).groupby(days.year)[["y", "t"]].apply(
        lambda g: g.loc[g["t"] == 1, "y"].mean() - g.loc[g["t"] == 0, "y"].mean())
    yr = yr[yr.index < pd.Timestamp.now().year].dropna()
    if len(yr) >= fade_check.MIN_YEARS:
        t = yr.index.values.astype(float)
        T["R10"] = _ols(yr.values, t - t.mean(), -1)
    z2 = pd.Series(y ** 2, index=days)
    z2 = (z2 / z2.rolling(60).mean().shift(1)).values
    ev = np.zeros(n)
    for d in fomc:
        i = int(days.searchsorted(d if americas else d + pd.Timedelta(days=1)))
        if 60 < i < n:
            ev[i] = 1
    ok = np.isfinite(z2)
    T["R11"] = _ols(z2[ok], ev[ok], +1)
    dec = dxy.resample("YE").last()
    mk = px.resample("YE").last()
    yrs = [yy for yy in range(days[0].year + 1, pd.Timestamp.now().year - 1)]
    xs, ys = [], []
    for yy in yrs:
        try:
            xs.append(np.log(dec.loc[f"{yy}"].iloc[0] / dec.loc[f"{yy - 1}"].iloc[0]))
            ys.append(np.log(mk.loc[f"{yy + 1}"].iloc[0] / mk.loc[f"{yy}"].iloc[0]))
        except (KeyError, IndexError):
            continue
    rho, p2 = sps.spearmanr(xs, ys)
    T["R12"] = {"effect": float(np.arctanh(rho)), "se": float(1 / np.sqrt(max(len(xs) - 3, 1))), "rho": float(rho),
                "years": len(xs), "p": one_sided(rho, p2, -1)}
    return out


def summarise(markets: list[dict]) -> dict:
    out = {}
    for cid, (site, label, direction) in CLAIMS.items():
        rows = [(m["name"], m["tests"][cid]) for m in markets if cid in m["tests"] and "skipped" not in m["tests"][cid]]
        s = {"site_claim": site, "label": label, "direction": direction, "markets": len(rows), "by_market": {}}
        if cid in ("R8", "R9"):
            hits = [t["beats"] for _, t in rows]
            s["by_market"] = {nm: {"strength": round(t["strength"], 3), "bar": round(t["bar"], 3), "beats": t["beats"]} for nm, t in rows}
            s["count"] = int(sum(hits))
            s["p_claim"] = float(sps.binomtest(int(sum(hits)), len(rows), 0.05, alternative="greater").pvalue) if rows else 1.0
        else:
            ps = [t["p"] for _, t in rows]
            adj = lab.holm(ps) if ps else []
            s["by_market"] = {nm: {**{k: (round(v, 4) if isinstance(v, float) else v) for k, v in t.items()}, "p_holm": round(a, 4)}
                              for (nm, t), a in zip(rows, adj)}
            s["significant_after_holm"] = int(sum(a < 0.05 for a in adj))
            if direction == 0:
                k = int(sum(p < 0.05 for p in ps))
                s["count"] = k
                s["p_claim"] = float(sps.binomtest(k, len(rows), 0.05, alternative="greater").pvalue) if rows else 1.0
            else:
                k = int(sum(np.sign(t["effect"]) == direction for _, t in rows))
                s["same_direction"] = k
                s["p_claim"] = float(sps.binomtest(k, len(rows), 0.5, alternative="greater").pvalue) if rows else 1.0
                meta = lab.meta_random([t["effect"] for _, t in rows], [t["se"] for _, t in rows])
                p_pool = float(sps.norm.sf(meta["z"] * direction))
                s["pooled"] = {"effect": round(meta["pooled"], 4), "se": round(meta["se"], 4), "p_one_sided": round(p_pool, 5),
                               "I2": round(meta["I2"], 3)}
        out[cid] = s
    keys = list(out)
    for cid, a in zip(keys, lab.holm([out[c]["p_claim"] for c in keys])):
        s = out[cid]
        s["p_claim_holm"] = round(a, 5)
        if s["direction"] == 0:
            s["verdict"] = "replicates" if a < 0.05 else "does not replicate"
        else:
            sign_ok, pool_ok = a < 0.05, s["pooled"]["p_one_sided"] < 0.05
            s["verdict"] = "replicates" if sign_ok and pool_ok else ("partly" if (s["p_claim"] < 0.05 or pool_ok) else "does not replicate")
    return out


def main() -> None:
    dxy = lab.close("DX-Y.NYB", "1990-01-01")
    fomc = [pd.Timestamp(d) for d in pd.read_csv(EV / "fomc.csv")["date"]]
    mk = []
    for sym, name, rule, am in MARKETS:
        try:
            mk.append(market(sym, name, rule, am, dxy, fomc))
            print(f"  {name:<13} {mk[-1]['from']} .. {mk[-1]['to']}  {mk[-1]['days']} days", flush=True)
        except Exception as e:
            print(f"  {name}: skipped ({type(e).__name__}: {e})")
    res = {"markets": [{k: v for k, v in m.items() if k != "tests"} for m in mk], "claims": summarise(mk),
           "exploratory": {"R3 controlling for the turn of the month": {
               m["name"]: {k: round(v, 4) for k, v in m["tests"]["R3_exploratory_tom_controlled"].items()}
               for m in mk if "R3_exploratory_tom_controlled" in m["tests"]}}}
    lab.save("replication", res)
    for cid, s in res["claims"].items():
        extra = (f"same direction {s['same_direction']}/{s['markets']}, pooled p {s['pooled']['p_one_sided']:.3g}" if "same_direction" in s
                 else f"{s['count']}/{s['markets']} markets")
        print(f"{cid:<4} {s['label'][:48]:<48} {s['verdict']:<18} {extra}, claim p (Holm) {s['p_claim_holm']:.3g}")


if __name__ == "__main__":
    main()
