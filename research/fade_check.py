"""T8 · Fade check: is each claim that holds up getting weaker?

Market effects that hold up tend to shrink once people know about them (research/EFFECT_LIFECYCLE.md). This script
gives every "supported" claim on the site a yearly series of its effect and applies one rule, fixed before
looking at the results:

  1. Sign the series so the claimed direction is positive (the sign of its full-sample mean).
  2. Regress it on time with Newey-West errors. One-sided p for a slope *towards zero or beyond*.
  3. Compare the mean of the later half of the years with the earlier half.

  verdict  "fading"      slope towards zero with one-sided p < 0.05
           "weaker"      not significant, but the later half is under half the earlier half (or has flipped sign)
           "steady"      neither
           "too few years"  fewer than 8 yearly values

Claims where fading has no meaning (natural cycles, the "effects fade" claim itself) or that rest on too few events
(about ten yield-curve inversions) are listed in EXEMPT with the reason. tests/test_fade_check.py fails if a
supported claim is in neither PROBES nor EXEMPT, so a new claim that holds up can't skip the check.

    .venv/bin/python research/fade_check.py   -> research/out/fade_check.json (run.py also runs it)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402
import flows_calendar as F  # noqa: E402

EV = Path(__file__).resolve().parent / "events"
MIN_YEARS = 8

EXEMPT = {
    "a5-r-fade": "This claim is itself the fade finding (research/EFFECT_LIFECYCLE.md).",
    "a10-a10-solar": "A physical cycle of the Sun, not a market effect: nothing for traders to arbitrage away.",
    "a10-a10-enso": "A physical climate cycle, not a market effect: nothing for traders to arbitrage away.",
    "a4-a4-curve": "About ten inversions since 1965: too few events for a yearly trend. Re-check after the next recession.",
}


# ------------------------------------------------------------------ the rule

def assess(years, values) -> dict:
    t = np.asarray(years, float)
    v = np.asarray(values, float)
    ok = np.isfinite(t) & np.isfinite(v)
    t, v = t[ok], v[ok]
    if len(v) < MIN_YEARS:
        return {"verdict": "too few years", "years": int(len(v))}
    sign = 1.0 if v.mean() >= 0 else -1.0
    s = v * sign
    fit = lab.ols_nw(s, np.column_stack([np.ones(len(s)), t - t.mean()]), ["const", "trend"])["coef"]["trend"]
    p_fade = fit["p"] / 2 if fit["b"] < 0 else 1 - fit["p"] / 2
    h = len(s) // 2
    early, late = float(s[:h].mean()), float(s[h:].mean())
    if p_fade < 0.05:
        verdict = "fading"
    elif early > 0 and late < 0.5 * early:
        verdict = "weaker"
    else:
        verdict = "steady"
    return {"verdict": verdict, "years": int(len(s)), "from": int(t[0]), "to": int(t[-1]), "direction": int(sign),
            "trend_per_decade": round(fit["b"] * 10 * sign, 4), "p_fade_one_sided": round(float(p_fade), 4),
            "early_half": round(early * sign, 4), "late_half": round(late * sign, 4),
            "series": {str(int(a)): round(float(b), 4) for a, b in zip(t, v)}}


# ------------------------------------------------------------------ probes: claim -> yearly effect

def _sensex_returns() -> pd.Series:
    return lab.logret(lab.sensex()) * 1e4  # bp/day


def expiry_window() -> tuple[pd.Index, np.ndarray, str]:
    """Day after monthly expiry to the 3rd trading day of the next month: bp/day inside minus outside, per year."""
    r = _sensex_returns()
    days = r.index
    inside = np.zeros(len(days), bool)
    for i in lab.nse_monthly_expiries(days):
        nxt = np.where(days.to_period("M") == days[i].to_period("M") + 1)[0]
        if len(nxt) >= 3:
            inside[i + 1:nxt[2] + 1] = True
    df = pd.DataFrame({"r": r.values, "in": inside}, index=days)
    g = df.groupby(df.index.year)
    eff = g.apply(lambda x: x.loc[x["in"], "r"].mean() - x.loc[~x["in"], "r"].mean())
    return eff.index, eff.values, "Sensex, bp/day inside the window minus outside"


def halloween() -> tuple[pd.Index, np.ndarray, str]:
    """S&P 500: mean monthly log return Nov-Apr minus May-Oct, by season year (Nov y-1 to Oct y)."""
    px = lab.close("^GSPC", "1950-01-01")
    m = np.log(px.resample("ME").last()).diff().dropna() * 100
    season_year = m.index.year + (m.index.month >= 11)
    winter = m.index.month.isin([11, 12, 1, 2, 3, 4])
    df = pd.DataFrame({"r": m.values, "w": winter, "y": season_year})
    g = df.groupby("y")[["r", "w"]]
    eff = g.apply(lambda x: x.loc[x["w"], "r"].mean() - x.loc[~x["w"], "r"].mean() if x["w"].sum() == 6 and (~x["w"]).sum() == 6 else np.nan)
    return eff.index, eff.values, "S&P 500, % a month, Nov-Apr minus May-Oct"


def _event_days(days: pd.DatetimeIndex) -> list[int]:
    out = []
    for d in F.BUDGETS:
        out.append(lab.on_or_after(days, pd.Timestamp(d)))
    for d in pd.read_csv(EV / "rbi_policy.csv")["date"]:
        out.append(lab.on_or_after(days, pd.Timestamp(d)))
    for d in pd.read_csv(EV / "fomc.csv")["date"]:  # the Indian session after the US decision
        out.append(lab.on_or_after(days, pd.Timestamp(d) + pd.Timedelta(days=1)))
    return sorted(i for i in set(out) if 60 <= i < len(days))


def event_moves() -> tuple[pd.Index, np.ndarray, str]:
    """Budget, RBI and day-after-Fed sessions: squared move over the mean squared move of the 60 sessions before,
    minus 1 (about 0 when event days are ordinary)."""
    r2 = _sensex_returns() ** 2
    days = r2.index
    rows = []
    for i in _event_days(days):
        typical = r2.values[i - 60:i].mean()
        if typical > 0:
            rows.append((days[i].year, r2.values[i] / typical - 1))
    df = pd.DataFrame(rows, columns=["y", "v"]).groupby("y")["v"].mean()
    return df.index, df.values, "Sensex, event-day variance over the previous 60 sessions' variance, minus 1"


def vix_crush() -> tuple[pd.Index, np.ndarray, str]:
    """India VIX: log change from the session before the Budget to the session after."""
    vix = lab.close("^INDIAVIX", "2008-01-01")
    lv = np.log(vix)
    days = lv.index
    rows = []
    for d in F.BUDGETS:
        i = lab.on_or_after(days, pd.Timestamp(d))
        if 1 <= i < len(days) - 1 and abs((days[i] - pd.Timestamp(d)).days) <= 4:
            rows.append((days[i].year, -(lv.iloc[i + 1] - lv.iloc[i - 1]) * 100))
    df = pd.DataFrame(rows, columns=["y", "v"]).groupby("y")["v"].mean()
    return df.index, df.values, "India VIX, % fall across the Budget (positive = fell)"


def cape() -> tuple[pd.Index, np.ndarray, str]:
    """Correlation of log CAPE with the next 10 years' real return, within each decade of start dates."""
    from cycles import sources as S
    sh = S.shiller_monthly()
    fwd10 = ((sh["real_tr"].shift(-120) / sh["real_tr"]) ** 0.1 - 1) * 100
    df = pd.DataFrame({"x": np.log(sh["cape"]), "y": fwd10}).dropna()
    dec = (df.index.year // 10) * 10
    eff = df.groupby(dec).apply(lambda g: g["x"].corr(g["y"]) if len(g) >= 60 else np.nan)
    return eff.index + 5, eff.values, "US, correlation of log CAPE with next-10-year real return, per decade of start"


PROBES = {
    "a5-r-expiry": expiry_window,
    "a5-r-halloween": halloween,
    "a5-r-voldays": event_moves,
    "a5-r-volcrush": vix_crush,
    "a6-a6-cape": cape,
}


def run() -> dict:
    res = {"rule": "slope towards zero, Newey-West, one-sided p < 0.05 = fading; later half under half of earlier = weaker",
           "claims": {}, "exempt": EXEMPT}
    for cid, probe in PROBES.items():
        years, values, what = probe()
        res["claims"][cid] = {"measure": what, **assess(years, values)}
    return res


def main() -> None:
    res = run()
    lab.save("fade_check", res)
    for cid, r in res["claims"].items():
        extra = f"  early {r['early_half']:+.3f} -> late {r['late_half']:+.3f}, p {r['p_fade_one_sided']:.3f}" if "early_half" in r else ""
        print(f"{cid:<16} {r['verdict']:<14}{extra}")


if __name__ == "__main__":
    main()
