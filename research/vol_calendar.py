"""#5 A calendar of when volatility arrives. Pre-registered (H5.1-H5.4).

Model: GARCH(1,1)-t refit every January on all earlier data (walk-forward). For each day, z^2 = r^2 / h is the move
relative to what volatility clustering alone predicted (1 on average). Event days are compared with other days.

Event -> Indian trading day it lands on:
  Union Budget (incl. interim)   the day itself (presented 11:00 IST)
  RBI policy                     the day itself
  India election results         the day itself (2009 was a Saturday -> Monday)
  NSE monthly expiry             the day itself
  FOMC decision                  next Indian trading day (statement comes after Indian close)
  US CPI release                 next Indian trading day (08:30 New York = evening IST)
  US monthly option expiry       next Indian trading day (3rd Friday -> Monday)

    .venv/bin/python research/vol_calendar.py    -> research/out/vol_calendar.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402
import flows_calendar as F  # noqa: E402

RNG = np.random.default_rng(505)
N_NULL = 5000
EV = Path(__file__).resolve().parent / "events"
INTERIM = ["2004-02-03", "2009-02-16", "2014-02-17", "2019-02-01", "2024-02-01"]
EPS = 1e-3


def event_days(days: pd.DatetimeIndex) -> dict[str, list[int]]:
    def same(dates):
        out = []
        for d in dates:
            d = pd.Timestamp(d)
            if days[0] <= d <= days[-1]:
                i = lab.on_or_after(days, d)
                if i < len(days) and (days[i] - d).days <= 4:
                    out.append(i)
        return sorted(set(out))

    def next_(dates):
        return same([pd.Timestamp(d) + pd.Timedelta(days=1) for d in dates])

    E = {"Union Budget": same(F.BUDGETS + INTERIM),
         "RBI policy": same(pd.read_csv(EV / "rbi_policy.csv")["date"]),
         "Election results": same(pd.read_csv(EV / "india_elections.csv")["date"]),
         "NSE monthly expiry": lab.nse_monthly_expiries(days),
         "FOMC (next Indian day)": next_(pd.read_csv(EV / "fomc.csv")["date"]),
         "US CPI (next Indian day)": next_(pd.read_csv(EV / "us_cpi.csv")["date"]),
         "US option expiry (next Indian day)": next_([days[i] for i in lab.world_expiry(days, "3fri")])}
    return E


def prepare(px: pd.Series):
    r = lab.logret(px)
    h = lab.garch_walk_forward(r)
    ok = h.notna()
    r, h = r[ok], h[ok]
    z2 = (r.values * 100) ** 2 / h.values
    # Deviation (14 Dec 2026, see PREREGISTRATION.md): GARCH has no weekday term, and Mondays carry weekend news, so
    # events that always fall on one weekday (US option expiry -> Monday) looked inflated. z2 is divided by its
    # weekday mean, estimated on past data only (expanding), and nulls shuffle within year *and* weekday.
    wd = r.index.weekday.values
    adj = np.ones(len(z2))
    sums, cnts = np.zeros(5), np.zeros(5)
    tot_s, tot_c = 0.0, 0
    for t in range(len(z2)):
        if cnts[wd[t]] >= 50:
            adj[t] = (sums[wd[t]] / cnts[wd[t]]) / (tot_s / tot_c)
        sums[wd[t]] += z2[t]
        cnts[wd[t]] += 1
        tot_s += z2[t]
        tot_c += 1
    z2 = z2 / adj
    return r, h * adj, z2


def h51(r: pd.Series, z2: np.ndarray, E: dict) -> dict:
    days = r.index
    n = len(days)
    lz = np.log(z2 + EPS)
    out = {}
    mid = days[n // 2]
    for k, ev in E.items():
        m = np.zeros(n, bool)
        m[ev] = True
        if m.sum() < 5:
            continue
        real = lz[m].mean() - lz[~m].mean()
        null = []
        for _ in range(N_NULL):
            s = lab.shuffle_within_year_weekday(m, days, RNG)
            null.append(lz[s].mean() - lz[~s].mean())
        null = np.array(null)
        vr = z2[m].mean() / z2[~m].mean()
        # bootstrap CI for the variance ratio (resample event days)
        ze, zo = z2[m], z2[~m]
        bs = [RNG.choice(ze, len(ze)).mean() / zo.mean() for _ in range(2000)]
        halves = {}
        for tag, sel in (("first half", days < mid), ("second half", days >= mid)):
            if (m & sel).sum() >= 3:
                halves[tag] = round(float(z2[m & sel].mean() / z2[~m & sel].mean()), 2)
        out[k] = {"days": int(m.sum()), "log_z2_gap": float(real), "p": lab.perm_p(real, null, "greater"),
                  "variance_ratio": float(vr), "vr_ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                  "abs_z_ratio": float(np.sqrt(z2[m]).mean() / np.sqrt(z2[~m]).mean()), "halves_vr": halves}
    adj = lab.holm([v["p"] for v in out.values()])
    for (k, v), a in zip(out.items(), adj):
        v["p_holm"] = a
        same = len(v["halves_vr"]) == 2 and all(x > 1 for x in v["halves_vr"].values())
        if a < 0.05 and same and v["variance_ratio"] >= 1.25:
            v["verdict"] = "holds up"
        elif v["p"] < 0.05:
            v["verdict"] = "partly"
        elif v["vr_ci95"][1] < 1.25:
            v["verdict"] = "ruled out (no 25% extra variance)"
        else:
            v["verdict"] = "not proven"
    return out


def h52(E_vix: dict, vix: pd.Series) -> dict:
    """India VIX: change over the 5 days before (t-6 -> t-1) and across the event (t-1 -> t+1), vs random days."""
    lv = np.log(vix)
    days = lv.index
    n = len(days)
    out = {}
    for k in ("Union Budget", "Election results", "RBI policy"):
        ev = [i for i in E_vix[k] if 6 <= i < n - 1]
        if len(ev) < 3:
            continue
        pre = np.array([lv.iloc[i - 1] - lv.iloc[i - 6] for i in ev])
        post = np.array([lv.iloc[i + 1] - lv.iloc[i - 1] for i in ev])
        npre, npost = [], []
        yrs = days.year.values
        pools = {}
        for y in set(yrs[ev]):
            idx = np.where(yrs == y)[0]
            pools[y] = idx[(idx >= 6) & (idx < n - 1)]
        ev_pools = [pools[yrs[i]] for i in ev]
        for _ in range(N_NULL):
            fake = np.array([p_[RNG.integers(len(p_))] for p_ in ev_pools])
            npre.append(np.mean(lv.values[fake - 1] - lv.values[fake - 6]))
            npost.append(np.mean(lv.values[fake + 1] - lv.values[fake - 1]))
        out[k] = {"events": len(ev), "pre_5d_pct": float((np.exp(pre.mean()) - 1) * 100),
                  "across_event_pct": float((np.exp(post.mean()) - 1) * 100),
                  "p_pre_rise": lab.perm_p(pre.mean(), np.array(npre), "greater"),
                  "p_post_fall": lab.perm_p(post.mean(), np.array(npost), "less"),
                  "share_events_post_fall": float(np.mean(post < 0))}
    return out


def h53(r: pd.Series, h: pd.Series, z2: np.ndarray, E: dict, start: str = "2012-01-01") -> dict:
    """Out-of-sample: GARCH vs GARCH x event multipliers learned from earlier events only (shrunk toward 1).
    QLIKE loss; Diebold-Mariano with Newey-West errors."""
    days = r.index
    n = len(days)
    kinds = list(E)
    which = {}
    for k, ev in E.items():
        for i in ev:
            which.setdefault(i, []).append(k)
    mult = np.ones(n)
    hist = {k: [] for k in kinds}
    for t in range(n):
        ks = which.get(t, [])
        if ks:
            m = 1.0
            for k in ks:
                past = hist[k]
                m *= (np.sum(past) + 5 * 1.0) / (len(past) + 5)  # shrink to 1 with 5 pseudo-events
            mult[t] = m
            for k in ks:
                hist[k].append(z2[t])
    r2 = (r.values * 100) ** 2
    h0 = h.values
    h1 = h0 * mult
    sel = (days >= start)

    def qlike(rr, hh):
        x = (rr + 1e-8) / hh
        return x - np.log(x) - 1

    l0, l1 = qlike(r2[sel], h0[sel]), qlike(r2[sel], h1[sel])
    d = l0 - l1
    fit = lab.ols_nw(d, np.ones((len(d), 1)), ["mean_gain"])
    ev_sel = sel & (mult != 1)
    return {"from": start, "days": int(sel.sum()), "event_days": int(ev_sel.sum()),
            "qlike_garch": float(l0.mean()), "qlike_with_calendar": float(l1.mean()),
            "improvement_pct": float((l0.mean() - l1.mean()) / l0.mean() * 100),
            "dm_t": fit["coef"]["mean_gain"]["t"], "p_one_sided": float(stats.norm.sf(fit["coef"]["mean_gain"]["t"])),
            "event_days_only_improvement_pct": float((qlike(r2[ev_sel], h0[ev_sel]).mean() - qlike(r2[ev_sel], h1[ev_sel]).mean())
                                                     / qlike(r2[ev_sel], h0[ev_sel]).mean() * 100),
            "final_multipliers": {k: float((np.sum(v) + 5) / (len(v) + 5)) for k, v in hist.items()}}


def h54(r: pd.Series, E: dict) -> dict:
    days = r.index
    n = len(days)
    a = np.abs(r.values)
    top = a >= np.quantile(a, 0.95)  # raw biggest moves, as pre-registered; the null now matches weekday
    m = np.zeros(n, bool)
    for ev in E.values():
        m[ev] = True
    share_days = m.mean()
    k = int((top & m).sum())
    bt = stats.binomtest(k, int(top.sum()), share_days, alternative="greater")
    # within-year shuffle null (keeps the yearly volatility mix)
    null = [int((top & lab.shuffle_within_year_weekday(m, days, RNG)).sum()) for _ in range(2000)]
    return {"event_share_of_days": float(share_days), "event_share_of_top5pct": float(k / top.sum()),
            "top_days": int(top.sum()), "event_top_days": k, "p_binomial": float(bt.pvalue),
            "p_shuffle": lab.perm_p(k, np.array(null), "greater")}


def biggest_days(r: pd.Series, E: dict, top: int = 25) -> list:
    """Which of the market's biggest moves were scheduled events?"""
    lab_of = {}
    for k, ev in E.items():
        for i in ev:
            lab_of.setdefault(i, []).append(k)
    a = np.abs(r.values)
    o = np.argsort(-a)[:top]
    return [{"date": f"{r.index[i]:%Y-%m-%d}", "move_pct": round(float(r.values[i] * 100), 2),
             "events": lab_of.get(int(i), [])} for i in o]


def storm_calendar(mults: dict, horizon_days: int = 200) -> list:
    """Scheduled events from tomorrow on, with the learned variance multiplier (dates known today)."""
    today = pd.Timestamp.now().normalize()
    bd = pd.bdate_range(today, today + pd.Timedelta(days=horizon_days))
    rows = []
    for d in pd.read_csv(EV / "fomc.csv")["date"]:
        d = pd.Timestamp(d)
        if today <= d <= bd[-1]:
            rows.append((d + pd.offsets.BDay(1), "FOMC (next Indian day)", "Fed decision " + d.strftime("%d %b")))
    for d in pd.read_csv(EV / "rbi_policy.csv")["date"]:
        d = pd.Timestamp(d)
        if today <= d <= bd[-1]:
            rows.append((d, "RBI policy", "RBI policy"))
    if today <= pd.Timestamp("2027-02-01") <= bd[-1]:
        rows.append((pd.Timestamp("2027-02-01"), "Union Budget", "Union Budget 2027-28 (expected 1 Feb)"))
    for p in pd.period_range(today, bd[-1], freq="M"):
        e = lab.nse_monthly_rule(p)
        if today <= e <= bd[-1]:
            rows.append((e, "NSE monthly expiry", "Nifty monthly expiry (holiday may move it a day earlier)"))
        d3 = lab._nth_weekday(p, 4, 3)
        if today <= d3 <= bd[-1]:
            rows.append((d3 + pd.offsets.BDay(1), "US option expiry (next Indian day)", "US monthly options expiry " + d3.strftime("%d %b")))
    rows.sort()
    return [{"date": f"{d:%Y-%m-%d}", "kind": k, "label": lbl, "variance_multiplier": round(mults.get(k, 1.0), 2)} for d, k, lbl in rows]


def run_market(px: pd.Series, name: str) -> dict:
    r, h, z2 = prepare(px)
    E = event_days(r.index)
    return {"market": name, "from": f"{r.index[0]:%Y-%m-%d}", "to": f"{r.index[-1]:%Y-%m-%d}",
            "H5_1": h51(r, z2, E), "H5_3": h53(r, h, z2, E), "H5_4": h54(r, E), "H5_1_unadjusted": h51(r, (r.values * 100) ** 2 / (h.values), E), "biggest_days": biggest_days(r, E)}


def main() -> None:
    res = {"sensex": run_market(lab.sensex(), "Sensex"), "nifty": run_market(lab.nifty(), "Nifty 50")}
    vix = lab.close("^INDIAVIX", "2008-01-01").dropna()
    vix = vix[vix > 0]
    res["H5_2_india_vix"] = h52(event_days(vix.index), vix)
    res["storm_calendar"] = storm_calendar(res["sensex"]["H5_3"]["final_multipliers"])
    lab.save("vol_calendar", res)
    for mk in ("sensex", "nifty"):
        R = res[mk]
        print(f"\n{R['market']} {R['from']}..{R['to']}")
        for k, v in R["H5_1"].items():
            print(f"  {k:36s} n{v['days']:4d}  var x{v['variance_ratio']:.2f} [{v['vr_ci95'][0]:.2f},{v['vr_ci95'][1]:.2f}]  |z| x{v['abs_z_ratio']:.2f}"
                  f"  p {v['p']:.4f} holm {v['p_holm']:.3f}  halves {v['halves_vr']}  -> {v['verdict']}")
        print("  H5.3", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in R["H5_3"].items()})
        print("  H5.4", R["H5_4"])
        print("  biggest", [(b["date"], b["move_pct"], b["events"]) for b in R["biggest_days"][:12]])
    print("\nH5.2", res["H5_2_india_vix"])
    print("storm", res["storm_calendar"][:10])


if __name__ == "__main__":
    main()
