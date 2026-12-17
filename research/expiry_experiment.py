"""#2 SEBI's rule changes as natural experiments: is the post-expiry window an expiry effect or turn-of-month?
Pre-registered in research/PREREGISTRATION.md (H2.1-H2.6).

Identification: the last Thursday lands anywhere from the 25th to the 31st, so in some months the days after expiry
come before month-end and in others they coincide with it. Regressing daily returns on both sets of dummies (with
month fixed effects) separates the two. The key null permutes each month's expiry *position* (trading days before
month-end) across months: it keeps the turn of month, volatility and every month's returns exactly as they were, and
only breaks the link between returns and where expiry fell.

    .venv/bin/python research/expiry_experiment.py   -> research/out/expiry_experiment.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402

RNG = np.random.default_rng(202)
N_PERM = 5000
MEANINGFUL_BP = 5.0


def design(days: pd.DatetimeIndex, expiries: list[int]):
    n = len(days)
    f, l = lab.month_position(days)
    tom = ((l == -1) | (f <= 3)).astype(float)
    post = lab.days_after(n, expiries, 1, 3).astype(float)
    return tom, post, f, l


def fe_fit(y: np.ndarray, X: np.ndarray, groups: np.ndarray, names: list[str]) -> dict:
    """Month fixed effects by demeaning, then OLS with Newey-West errors."""
    yd = lab.demean_by(y, groups)
    Xd = np.column_stack([lab.demean_by(X[:, j], groups) for j in range(X.shape[1])])
    return lab.ols_nw(yd, Xd, names)


def quick_b(yd: np.ndarray, Xd: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(Xd, yd, rcond=None)[0]


def expiry_offsets(days: pd.DatetimeIndex, expiries: list[int]) -> dict:
    """Month -> expiry position counted from the month's last trading day (0 = last day, 1 = one before ...)."""
    _, l = lab.month_position(days)
    ym = days.to_period("M")
    return {ym[i]: int(-l[i] - 1) for i in expiries}


_POS_CACHE: dict = {}


def expiries_from_offsets(days: pd.DatetimeIndex, months, offs) -> list[int]:
    key = (days[0], days[-1], len(days))
    if key not in _POS_CACHE:
        ym = days.to_period("M")
        _, l = lab.month_position(days)
        _POS_CACHE[key] = {(p, int(-ll - 1)): i for i, (p, ll) in enumerate(zip(ym, l))}
    look = _POS_CACHE[key]
    return [look[(p, int(o))] for p, o in zip(months, offs) if (p, int(o)) in look]


def separation(px: pd.Series, name: str, start_fo: str = "2000-06-01") -> dict:
    r = lab.logret(px)
    r = r[r.index >= start_fo]
    days = r.index
    y = r.values * 1e4  # basis points
    ex = lab.nse_monthly_expiries(days)
    tom, post, f, l = design(days, ex)
    groups = pd.factorize(days.to_period("M"))[0]
    X = np.column_stack([tom, post])
    fit = fe_fit(y, X, groups, ["turn_of_month", "post_expiry_1_3"])
    # same without month FE (plain), for reference
    plain = lab.ols_nw(y, np.column_stack([np.ones(len(y)), tom, post]), ["const", "turn_of_month", "post_expiry_1_3"])
    # overlap description
    both = int(((tom == 1) & (post == 1)).sum())
    only_post = int(((tom == 0) & (post == 1)).sum())
    only_tom = int(((tom == 1) & (post == 0)).sum())

    # ---- month-offset permutation null for the post-expiry coefficient (H2.2) and ToM (H2.1 kept fixed)
    offs = expiry_offsets(days, ex)
    months = list(offs.keys())
    ov = np.array(list(offs.values()))
    yd = lab.demean_by(y, groups)
    tomd = lab.demean_by(tom, groups)
    null_post, null_tom = [], []
    for _ in range(N_PERM):
        fake = expiries_from_offsets(days, months, RNG.permutation(ov))
        pf = lab.days_after(len(days), fake, 1, 3).astype(float)
        b = quick_b(yd, np.column_stack([tomd, lab.demean_by(pf, groups)]))
        null_tom.append(b[0])
        null_post.append(b[1])
    real_tom = fit["coef"]["turn_of_month"]["b"]
    real_post = fit["coef"]["post_expiry_1_3"]["b"]
    p_post_perm = lab.perm_p(real_post, np.array(null_post), "greater")

    # ---- ToM placebo: the same 4-day shape (last day + first 3) slid to every other position in the month
    placebo = {}
    for shift in range(4, 16):  # block = trading days shift..shift+3 of the month
        pm = ((f >= shift) & (f <= shift + 3)).astype(float)
        b = quick_b(yd, np.column_stack([lab.demean_by(pm, groups), lab.demean_by(post, groups)]))
        placebo[f"days {shift}-{shift + 3}"] = round(float(b[0]), 2)

    # ---- halves
    mid = days[len(days) // 2]
    halves = {}
    for lab_, sel in ((f"{days[0].year}-{mid.year}", days < mid), (f"{mid.year}-{days[-1].year}", days >= mid)):
        g = pd.factorize(days[sel].to_period("M"))[0]
        h = fe_fit(y[sel], X[sel], g, ["turn_of_month", "post_expiry_1_3"])
        halves[lab_] = {k: round(v["b"], 2) for k, v in h["coef"].items()}

    # ---- 2-D table: mean return by (days after expiry k) x (position from month end)
    rel = lab.rel_to_event(len(days), ex, -6, 6)
    tab = {}
    for k in range(-3, 5):
        row = {}
        for pos in (-4, -3, -2, -1, 1, 2, 3, 4):
            sel = (rel == k) & (((l == pos) if pos < 0 else (f == pos)))
            if sel.sum() >= 8:
                row[str(pos)] = {"bp": round(float(y[sel].mean()), 1), "n": int(sel.sum())}
        tab[str(k)] = row

    # ---- H2.3 gap days: last 6..2 trading days of the month, split by whether expiry has passed
    gap = (l >= -6) & (l <= -2)
    after = np.zeros(len(days), bool)
    ym = days.to_period("M")
    exm = {ym[i]: i for i in ex}
    for j in np.where(gap)[0]:
        e = exm.get(ym[j])
        if e is not None and j > e:
            after[j] = True
    gsel = gap & np.array([ym[j] in exm for j in range(len(days))])
    Lpos = np.column_stack([(l[gsel] == k).astype(float) for k in (-6, -5, -4, -3)])  # -2 is the base
    h23 = lab.ols_nw(y[gsel], np.column_stack([np.ones(gsel.sum()), after[gsel].astype(float), Lpos]),
                     ["const", "after_expiry", "l-6", "l-5", "l-4", "l-3"])
    # permutation: reassign expiry offsets across months, recompute 'after'
    null23 = []
    Xbase = np.column_stack([np.ones(gsel.sum()), Lpos])
    gidx = np.where(gsel)[0]
    for _ in range(N_PERM):
        fake = expiries_from_offsets(days, months, RNG.permutation(ov))
        fm = {ym[i]: i for i in fake}
        a = np.array([1.0 if (fm.get(ym[j]) is not None and j > fm[ym[j]]) else 0.0 for j in gidx])
        b = np.linalg.lstsq(np.column_stack([Xbase[:, :1], a, Xbase[:, 1:]]), y[gsel], rcond=None)[0]
        null23.append(b[1])
    real23 = h23["coef"]["after_expiry"]["b"]

    return {"market": name, "from": f"{days[0]:%Y-%m-%d}", "to": f"{days[-1]:%Y-%m-%d}", "days": len(days),
            "months": len(months), "expiry_offset_counts": {int(k): int(v) for k, v in zip(*np.unique(ov, return_counts=True))},
            "overlap_days": {"tom_and_post": both, "post_only": only_post, "tom_only": only_tom},
            "fe_fit": fit, "plain_fit": plain,
            "H2_1_tom": {"b_bp": real_tom, "p_nw": fit["coef"]["turn_of_month"]["p"] / 2 if real_tom > 0 else 1 - fit["coef"]["turn_of_month"]["p"] / 2,
                         "se": fit["coef"]["turn_of_month"]["se"],
                         "placebo_positions_bp": placebo,
                         "rank_vs_placebos": int(sum(v >= real_tom for v in placebo.values()))},
            "H2_2_post": {"b_bp": real_post, "se": fit["coef"]["post_expiry_1_3"]["se"],
                          "p_nw_one_sided": fit["coef"]["post_expiry_1_3"]["p"] / 2 if real_post > 0 else 1 - fit["coef"]["post_expiry_1_3"]["p"] / 2,
                          "p_offset_permutation": p_post_perm,
                          "null_mean": float(np.mean(null_post)), "null_sd": float(np.std(null_post))},
            "H2_3_gap_days": {"b_bp": real23, "se": h23["coef"]["after_expiry"]["se"], "n_days": int(gsel.sum()),
                              "n_after": int(after[gsel].sum()),
                              "p_offset_permutation": lab.perm_p(real23, np.array(null23), "greater")},
            "halves": halves, "table_k_by_monthpos": tab}


def tuesday_switch(px: pd.Series, name: str) -> dict:
    """H2.4: real vs phantom expiry, as a difference-in-differences around Sep 2025.
    Before the switch the real expiry is Thursday and the phantom is the Tuesday of the same week; after, the real
    expiry is Tuesday and the phantom is Thursday. Bump = mean return on days +1..+2 after."""
    r = lab.logret(px)
    r = r[r.index >= "2010-01-01"]
    days = r.index
    y = r.values * 1e4
    n = len(days)
    thu = lab.nse_monthly_expiries(days, phantom_thursday=True)
    tue = []
    for p in pd.period_range(days[0], days[-1], freq="M"):
        i = lab._snap_back(days, lab._last_weekday(p, 1), p)
        if i is not None:
            tue.append(i)
    post_switch = days >= lab.NSE_TUESDAY
    out = {}
    for lab_, ev in (("after Thursday", thu), ("after Tuesday", tue)):
        m = lab.days_after(n, ev, 1, 2)
        out[lab_] = {"before_switch_bp": round(float(y[m & ~post_switch].mean()), 1),
                     "since_switch_bp": round(float(y[m & post_switch].mean()), 1),
                     "n_since": int((m & post_switch).sum())}
    # careful: since the switch, Thursday +1..+2 can fall into next-month ToM as well (also before). Report anyway.
    real_before = out["after Thursday"]["before_switch_bp"] - out["after Tuesday"]["before_switch_bp"]
    real_after = out["after Tuesday"]["since_switch_bp"] - out["after Thursday"]["since_switch_bp"]
    # bootstrap the since-switch contrast by month
    mt = lab.days_after(n, tue, 1, 2) & post_switch
    mh = lab.days_after(n, thu, 1, 2) & post_switch
    ym = days.to_period("M")
    months = sorted(set(ym[post_switch]))
    diffs = []
    for _ in range(5000):
        pick = RNG.choice(len(months), len(months), replace=True)
        a, b = [], []
        for k in pick:
            sel = ym == months[k]
            a += list(y[mt & sel])
            b += list(y[mh & sel])
        if a and b:
            diffs.append(np.mean(a) - np.mean(b))
    return {"market": name, "bumps": out, "real_minus_phantom_before_bp": round(real_before, 1),
            "real_minus_phantom_since_bp": round(real_after, 1), "months_since": len(months),
            "since_ci95": [round(float(np.percentile(diffs, 2.5)), 1), round(float(np.percentile(diffs, 97.5)), 1)],
            "p_since_gt0": float(np.mean(np.array(diffs) <= 0))}


def weekly(px_nifty: pd.Series) -> dict:
    """H2.5: day after a weekly expiry, with weekday and month fixed effects. Nifty weekly (Feb 2019-) and Bank Nifty
    weekly (Jun 2016 - Nov 2024; Wednesday from Sep 2023). Identified by holidays and the weekday switches."""
    r = lab.logret(px_nifty)
    r = r[r.index >= "2014-01-01"]
    days = r.index
    y = r.values * 1e4
    n = len(days)
    nw = lab.days_after(n, lab.nifty_weekly_expiries(days), 1, 1).astype(float)
    bw = lab.days_after(n, lab.banknifty_weekly_expiries(days), 1, 1).astype(float)
    mon = lab.days_after(n, lab.nse_monthly_expiries(days), 1, 1).astype(float)
    tom = lab.tom_mask(days).astype(float)
    wd = np.column_stack([(days.weekday == k).astype(float) for k in range(1, 5)])
    groups = pd.factorize(days.to_period("M"))[0]
    X = np.column_stack([nw, bw, mon, tom, wd])
    names = ["after_nifty_weekly", "after_banknifty_weekly", "after_monthly", "turn_of_month", "Tue", "Wed", "Thu", "Fri"]
    fit = fe_fit(y, X, groups, names)
    # How often does the post-weekly day differ from the weekday it usually is? (identifying variation)
    usual = {"nifty": int(((nw == 1) & (days.weekday != 4) & (days < lab.NSE_TUESDAY)).sum() + ((nw == 1) & (days.weekday != 2) & (days >= lab.NSE_TUESDAY)).sum()),
             "since_switch_days": int(((nw == 1) & (days >= lab.NSE_TUESDAY)).sum())}
    # Era contrast: mean Friday and Wednesday return before/after the Nifty Tuesday switch
    era = {}
    for wdn, k in (("Wed", 2), ("Fri", 4)):
        for tag, sel in (("Feb 2019-Aug 2025", (days >= "2019-02-14") & (days < lab.NSE_TUESDAY)), ("Sep 2025-", days >= lab.NSE_TUESDAY)):
            m = sel & (days.weekday == k)
            era[f"{wdn} {tag}"] = {"bp": round(float(y[m].mean()), 1), "n": int(m.sum())}
    # Permutation: shift the weekly-expiry dummy by whole weeks (keeps weekday structure, breaks the expiry link)
    yd = lab.demean_by(y, groups)
    Xd = np.column_stack([lab.demean_by(X[:, j], groups) for j in range(X.shape[1])])
    real = fit["coef"]["after_nifty_weekly"]["b"]
    null = []
    base_ev = np.array(lab.nifty_weekly_expiries(days))
    for _ in range(2000):
        sh = int(RNG.integers(-2, 3))  # move every expiry by -2..+2 trading days (a different weekday)
        if sh == 0:
            continue
        fake = np.clip(base_ev + sh, 0, n - 1)
        fk = lab.days_after(n, list(fake), 1, 1).astype(float)
        Xp = Xd.copy()
        Xp[:, 0] = lab.demean_by(fk, groups)
        null.append(quick_b(yd, Xp)[0])
    return {"fit": fit, "identifying": usual, "weekday_era": era,
            "p_nw_one_sided": fit["coef"]["after_nifty_weekly"]["p"] / 2 if real > 0 else 1 - fit["coef"]["after_nifty_weekly"]["p"] / 2}


def expiry_day_vol(px: pd.Series, name: str) -> dict:
    """H2.6: |return| / GARCH sigma on monthly expiry day vs other days, weekday and month FE."""
    r = lab.logret(px)
    h = lab.garch_walk_forward(r)
    ok = h.notna().values & (r.index >= "2004-01-01")
    r, h = r[ok], h[ok]
    days = r.index
    z = np.abs(r.values * 100) / np.sqrt(h.values)
    n = len(days)
    ex = lab.days_after(n, lab.nse_monthly_expiries(days), 0, 0).astype(float)
    wex = lab.days_after(n, lab.nifty_weekly_expiries(days), 0, 0).astype(float) * (1 - ex)
    wd = np.column_stack([(days.weekday == k).astype(float) for k in range(1, 5)])
    groups = pd.factorize(days.to_period("M"))[0]
    fit = fe_fit(z, np.column_stack([ex, wex, wd]), groups, ["monthly_expiry_day", "weekly_expiry_day", "Tue", "Wed", "Thu", "Fri"])
    return {"market": name, "mean_abs_z": round(float(z.mean()), 3), "fit": fit,
            "ratio_expiry_vs_other": round(float(z[ex == 1].mean() / z[ex == 0].mean()), 3)}


def pre_fo_sensex() -> dict:
    """Exploratory: was there a turn-of-month effect before index F&O existed (Sensex Jul 1997 - May 2000)?"""
    r = lab.logret(lab.sensex())
    out = {}
    for tag, a, b in (("Jul 1997 - May 2000 (no index F&O)", "1997-07-01", "2000-06-01"), ("Jun 2000 - 2026", "2000-06-01", "2100-01-01")):
        x = r[(r.index >= a) & (r.index < b)]
        m = lab.tom_mask(x.index)
        y = x.values * 1e4
        fit = lab.ols_nw(y, np.column_stack([np.ones(len(y)), m.astype(float)]), ["const", "tom"])
        out[tag] = {"tom_excess_bp": round(fit["coef"]["tom"]["b"], 1), "se": round(fit["coef"]["tom"]["se"], 1),
                    "p": round(fit["coef"]["tom"]["p"], 3), "months": int(len(set(x.index.to_period("M"))))}
    return out


def us_control(px: pd.Series) -> dict:
    """Exploratory: does the Nifty's turn-of-month survive controlling for the S&P 500's own returns
    (same calendar day and previous US session)?"""
    r = lab.logret(px)
    sp = lab.logret(lab.close("^GSPC", "2007-01-01"))
    sp_prev = sp.reindex(r.index, method="ffill").shift(0)  # US close of the previous calendar day ~ before India opens
    # US session that ended before India's session on date t is the US date t-1 (or earlier); use asof t-1.
    sp_lag = sp.shift(0).reindex(r.index - pd.Timedelta(days=1), method="ffill").values
    days = r.index
    y = r.values * 1e4
    tom = lab.tom_mask(days).astype(float)
    ok = np.isfinite(sp_lag)
    a = lab.ols_nw(y[ok], np.column_stack([np.ones(ok.sum()), tom[ok]]), ["const", "tom"])
    b = lab.ols_nw(y[ok], np.column_stack([np.ones(ok.sum()), tom[ok], sp_lag[ok] * 1e4]), ["const", "tom", "sp_prev_bp"])
    # US ToM itself
    sd = sp.index
    ys = sp.values * 1e4
    c = lab.ols_nw(ys, np.column_stack([np.ones(len(ys)), lab.tom_mask(sd).astype(float)]), ["const", "tom"])
    return {"nifty_tom_bp": round(a["coef"]["tom"]["b"], 1), "nifty_tom_bp_ctrl_sp": round(b["coef"]["tom"]["b"], 1),
            "p_ctrl": round(b["coef"]["tom"]["p"], 4), "sp_prev_beta": round(b["coef"]["sp_prev_bp"]["b"], 3),
            "sp_tom_bp": round(c["coef"]["tom"]["b"], 1), "sp_tom_p": round(c["coef"]["tom"]["p"], 4)}


def main() -> None:
    nif, sx = lab.nifty(), lab.sensex()
    res = {"separation": {"nifty": separation(nif, "Nifty 50"), "sensex": separation(sx, "Sensex")}}
    print("separation done")
    res["tuesday_switch"] = {"nifty": tuesday_switch(nif, "Nifty 50")}
    res["weekly"] = weekly(nif)
    print("weekly done")
    res["expiry_day_vol"] = {"nifty": expiry_day_vol(nif, "Nifty 50"), "sensex": expiry_day_vol(sx, "Sensex")}
    res["pre_fo_sensex"] = pre_fo_sensex()
    res["us_control"] = us_control(nif)

    # ---- confirmatory family (Sensex = longer sample is the primary market; Nifty reported alongside)
    S = res["separation"]["sensex"]
    fam = {"H2.1 turn of month (controls for expiry)": S["H2_1_tom"]["p_nw"],
           "H2.2 days after expiry (controls for ToM)": S["H2_2_post"]["p_offset_permutation"],
           "H2.3 gap days after vs before expiry": S["H2_3_gap_days"]["p_offset_permutation"],
           "H2.5 day after weekly expiry": res["weekly"]["p_nw_one_sided"],
           "H2.6 expiry-day move size": res["expiry_day_vol"]["sensex"]["fit"]["coef"]["monthly_expiry_day"]["p"]}
    adj = lab.holm(list(fam.values()))
    res["family"] = {k: {"p": round(v, 4), "p_holm": round(a, 4)} for (k, v), a in zip(fam.items(), adj)}
    lab.save("expiry_experiment", res)

    for mk in ("sensex", "nifty"):
        s = res["separation"][mk]
        c = s["fe_fit"]["coef"]
        print(f"\n{s['market']} {s['from']}..{s['to']}  months {s['months']}  offsets {s['expiry_offset_counts']}  overlap {s['overlap_days']}")
        print(f"  ToM   {c['turn_of_month']['b']:+6.1f} bp (se {c['turn_of_month']['se']:.1f})  placebo positions {s['H2_1_tom']['placebo_positions_bp']}")
        print(f"  Post  {c['post_expiry_1_3']['b']:+6.1f} bp (se {c['post_expiry_1_3']['se']:.1f})  perm p {s['H2_2_post']['p_offset_permutation']:.4f}")
        print(f"  Gap days after expiry {s['H2_3_gap_days']['b_bp']:+.1f} bp  perm p {s['H2_3_gap_days']['p_offset_permutation']:.4f}  n {s['H2_3_gap_days']['n_days']}")
        print(f"  halves {s['halves']}")
        print("  table k x month-pos:")
        for k, row in s["table_k_by_monthpos"].items():
            print(f"    k={k:>3}: " + "  ".join(f"{p}:{v['bp']:+6.1f}({v['n']})" for p, v in row.items()))
    print("\nTuesday switch", res["tuesday_switch"])
    w = res["weekly"]["fit"]["coef"]
    print("\nWeekly", {k: (round(v["b"], 1), round(v["p"], 3)) for k, v in w.items()}, res["weekly"]["identifying"], res["weekly"]["weekday_era"])
    for mk, v in res["expiry_day_vol"].items():
        print("Expiry-day vol", mk, v["ratio_expiry_vs_other"], {k: (round(c["b"], 3), round(c["p"], 4)) for k, c in v["fit"]["coef"].items()})
    print("Pre-F&O", res["pre_fo_sensex"])
    print("US control", res["us_control"])
    print("Family", res["family"])


if __name__ == "__main__":
    main()


# ====================================================================== exploratory (added after the confirmatory run)

def exploratory(px: pd.Series, name: str) -> dict:
    """Labelled exploratory. (a) every day around expiry and month-end as its own dummy, by era;
    (b) offset-permutation p for day +1 alone; (c) how unusual the post-switch real-minus-phantom gap is, against
    every 16-month window before the switch (an empirical null)."""
    r = lab.logret(px)
    r = r[r.index >= "2000-06-01"]
    days = r.index
    y = r.values * 1e4
    n = len(days)
    ex = lab.nse_monthly_expiries(days)
    f, l = lab.month_position(days)
    cols, names = [], []
    for k in (1, 2, 3):
        cols.append(lab.days_after(n, ex, k, k).astype(float)); names.append(f"exp+{k}")
    for pos in (-1, 1, 2, 3):
        cols.append(((l == pos) if pos < 0 else (f == pos)).astype(float)); names.append(f"month{pos:+d}")
    X = np.column_stack(cols)
    eras = {"2000-2012": (days < "2013-01-01"), "2013-2019": (days >= "2013-01-01") & (days < "2020-01-01"),
            "2020-2026": days >= "2020-01-01", "all": np.ones(n, bool)}
    by_era = {}
    for e, sel in eras.items():
        g = pd.factorize(days[sel].to_period("M"))[0]
        fit = fe_fit(y[sel], X[sel], g, names)
        by_era[e] = {k: [round(v["b"], 1), round(v["se"], 1)] for k, v in fit["coef"].items()}
    # (b) day +1 alone, offset permutation, controls for the 4 month-position dummies
    groups = pd.factorize(days.to_period("M"))[0]
    yd = lab.demean_by(y, groups)
    M = np.column_stack([lab.demean_by(X[:, j], groups) for j in range(3, 7)])
    e1 = lab.demean_by(X[:, 0], groups)
    real = quick_b(yd, np.column_stack([e1, M]))[0]
    offs = expiry_offsets(days, ex)
    months, ov = list(offs.keys()), np.array(list(offs.values()))
    null = []
    for _ in range(N_PERM):
        fake = expiries_from_offsets(days, months, RNG.permutation(ov))
        null.append(quick_b(yd, np.column_stack([lab.demean_by(lab.days_after(n, fake, 1, 1).astype(float), groups), M]))[0])
    null = np.array(null)
    day1 = {"b_bp": round(float(real), 1), "null_mean": round(float(null.mean()), 1), "null_sd": round(float(null.std()), 1),
            "p_offset_permutation": lab.perm_p(real, null, "greater")}
    # recent era only
    sel = days >= "2013-01-01"
    g2 = pd.factorize(days[sel].to_period("M"))[0]
    yd2 = lab.demean_by(y[sel], g2)
    M2 = np.column_stack([lab.demean_by(X[sel, j], g2) for j in range(3, 7)])
    real2 = quick_b(yd2, np.column_stack([lab.demean_by(X[sel, 0], g2), M2]))[0]
    dsel = days[sel]
    ex2 = lab.nse_monthly_expiries(dsel)
    offs2 = expiry_offsets(dsel, ex2)
    m2, ov2 = list(offs2.keys()), np.array(list(offs2.values()))
    null2 = []
    for _ in range(N_PERM):
        fake = expiries_from_offsets(dsel, m2, RNG.permutation(ov2))
        null2.append(quick_b(yd2, np.column_stack([lab.demean_by(lab.days_after(len(dsel), fake, 1, 1).astype(float), g2), M2]))[0])
    null2 = np.array(null2)
    day1_recent = {"b_bp": round(float(real2), 1), "null_mean": round(float(null2.mean()), 1),
                   "p_offset_permutation": lab.perm_p(real2, null2, "greater")}
    # (c) empirical null for the Tuesday-switch contrast: every 16-month window before Sep 2025,
    # (after real Thursday) - (after Tuesday of the same week), days +1..+2
    thu = lab.nse_monthly_expiries(days, phantom_thursday=True)
    tue = [i for i in (lab._snap_back(days, lab._last_weekday(p, 1), p) for p in pd.period_range(days[0], days[-1], freq="M")) if i is not None]
    mt, mu = lab.days_after(n, thu, 1, 2), lab.days_after(n, tue, 1, 2)
    ym = days.to_period("M")
    allm = sorted(set(ym[days < lab.NSE_TUESDAY]))
    win = []
    for s in range(0, len(allm) - 16):
        ss = np.isin(ym, allm[s:s + 16])
        win.append(float(y[mt & ss].mean() - y[mu & ss].mean()))
    win = np.array(win)
    return {"market": name, "by_era": by_era, "day1": day1, "day1_since_2013": day1_recent,
            "switch_empirical_null": {"windows": len(win), "mean": round(float(win.mean()), 1),
                                      "sd": round(float(win.std()), 1),
                                      "share_ge_53.8": round(float(np.mean(win >= 53.8)), 3),
                                      "p95": round(float(np.percentile(win, 95)), 1)}}


if __name__ == "__main__" and "--explore" in sys.argv:
    pass
