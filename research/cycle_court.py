"""#10 Cycle Court: test any timing claim with the repo's layers, and say how big an effect could still be hiding.
Pre-registered (H10.1-H10.3).

A claim is a condition on a daily feature table (pandas expression), a horizon in trading days and a direction:
    {"name": "Turn of month", "when": "tom == 1", "horizon": 1, "direction": "up"}
    {"name": "Full moon week is weak", "when": "moon_phase in [3, 4]", "horizon": 1, "direction": "down"}
Features (Sensex 1997-, one row per trading day): weekday, month, year, dom (calendar day), tdom (trading day of the
month), tdom_end (-1 = last), tom, exp_k (trading days since the last monthly expiry, 0 = expiry day), moon_phase (0-7,
0 = new), nakshatra (0-26), full_moon, new_moon, eclipse, <planet>_sign (0-11 sidereal) and <planet>_retro for Sun..Saturn
and Rahu, budget, rbi, fomc_next, cpi_next, election, diwali_window (Diwali -2..+5 days), prev_ret_bp.

Layers (the verdict rule of PREREGISTRATION.md):
  1. effect: mean h-day forward return on the claim's days minus on other days (bp; per day for h = 1)
  2. null: the claim's day mask circularly shifted against the market (at least a year away), 2,000 times; this keeps
     the claim's own clustering and the market's volatility clustering, and breaks only the link between them
  3. both halves: same sign in each half
  4. out of sample: the same after the claim's stated date (optional)
  5. size: the 95% bound |effect| + 1.96 x null sd; 'ruled out' when below the meaningful size (default 5 bp a day)
Verdicts: holds up / partly / ruled out / not proven.

    .venv/bin/python research/cycle_court.py          -> calibration, power, known claims, re-trial of old "No"s
    research/out/cycle_court.json, dashboard/data/court.js (for dashboard/court.html)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402
import flows_calendar as F  # noqa: E402

RNG = np.random.default_rng(1010)
EV = Path(__file__).resolve().parent / "events"
N_NULL = 2000
MEANINGFUL_BP_DAY = 5.0


# ------------------------------------------------------------------ features

def features(px: pd.Series) -> pd.DataFrame:
    days = px.index
    n = len(days)
    f, l = lab.month_position(days)
    X = pd.DataFrame(index=days)
    X["weekday"] = days.weekday
    X["month"] = days.month
    X["year"] = days.year
    X["dom"] = days.day
    X["tdom"] = f
    X["tdom_end"] = l
    X["tom"] = ((l == -1) | (f <= 3)).astype(int)
    ex = lab.nse_monthly_expiries(days)
    k = np.full(n, -1)
    last = None
    exs = set(ex)
    for i in range(n):
        if i in exs:
            last = i
        k[i] = i - last if last is not None else -1
    X["exp_k"] = k
    eph = pd.read_csv(lab.DATA / "ephemeris_daily.csv", parse_dates=["date"], index_col="date")
    full = eph.reindex(pd.date_range(days[0] - pd.Timedelta(days=3), days[-1]), method="ffill")
    e = full.reindex(days)
    ay = e["ayanamsa"]
    X["moon_phase"] = ((e["elongation"] % 360) // 45).astype(int).values
    X["nakshatra"] = (((e["moon"] - ay) % 360) // (360 / 27)).astype(int).values
    for p in ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "rahu"]:
        X[f"{p}_sign"] = (((e[p] - ay) % 360) // 30).astype(int).values
    for p in ["mercury", "venus", "mars", "jupiter", "saturn"]:
        d = ((full[p].diff() + 180) % 360 - 180).reindex(days).values
        X[f"{p}_retro"] = (d < 0).astype(int)
    ev = pd.read_csv(lab.ROOT / "research" / "out" / "planet_events.csv", parse_dates=["date"])

    def mark(dates, lag=0):
        m = np.zeros(n, int)
        for d in dates:
            i = lab.on_or_after(days, pd.Timestamp(d) + pd.Timedelta(days=lag))
            if 0 <= i < n and (days[i] - pd.Timestamp(d)).days <= 4 + lag:
                m[i] = 1
        return m

    X["full_moon"] = mark(ev.loc[ev["event"] == "Full moon", "date"])
    X["new_moon"] = mark(ev.loc[ev["event"] == "New moon", "date"])
    X["eclipse"] = mark(ev.loc[ev["detail"].fillna("").str.contains("eclipse"), "date"])
    X["budget"] = mark(F.BUDGETS)
    X["pre_budget"] = 0
    for i in np.where(X["budget"].values == 1)[0]:
        X.iloc[max(0, i - 5):i, X.columns.get_loc("pre_budget")] = 1
    X["rbi"] = mark(pd.read_csv(EV / "rbi_policy.csv")["date"])
    X["fomc_next"] = mark(pd.read_csv(EV / "fomc.csv")["date"], lag=1)
    X["cpi_next"] = mark(pd.read_csv(EV / "us_cpi.csv")["date"], lag=1)
    X["election"] = mark(pd.read_csv(EV / "india_elections.csv")["date"])
    # Diwali: new moon with the Sun in sidereal Libra (as research/nifty_deep.py), window -2..+5 trading days
    nm = ev[ev["event"] == "New moon"]
    dw = np.zeros(n, int)
    seen = set()
    for d in nm["date"]:
        s = int(((e["sun"].reindex([d], method="ffill").iloc[0] - e["ayanamsa"].reindex([d], method="ffill").iloc[0]) % 360) // 30) if d >= days[0] else -1
        if s == 6 and d.year not in seen and days[0] <= d <= days[-1]:
            seen.add(d.year)
            i = lab.on_or_after(days, d)
            dw[max(0, i - 2):min(n, i + 6)] = 1
    X["diwali_window"] = dw
    r = np.log(px).diff().values * 1e4
    X["prev_ret_bp"] = np.concatenate([[0.0], r[:-1]])
    return X


# ------------------------------------------------------------------ engine

def forward_bp(px: pd.Series, h: int) -> np.ndarray:
    lp = np.log(px.values)
    out = np.full(len(lp), np.nan)
    out[:-h] = (lp[h:] - lp[:-h]) * 1e4
    return out


def judge(mask: np.ndarray, fwd: np.ndarray, days: pd.DatetimeIndex, horizon: int = 1, direction: str = "up",
          since: str | None = None, meaningful_bp_day: float = MEANINGFUL_BP_DAY, n_null: int = N_NULL, rng=RNG) -> dict:
    ok = np.isfinite(fwd)
    m = mask & ok
    if m.sum() < 10 or (~m & ok).sum() < 10:
        return {"verdict": "too few days", "days": int(m.sum())}
    sgn = {"up": 1, "down": -1, "either": 0}[direction]

    def stat(mm):
        return fwd[mm & ok].mean() - fwd[~mm & ok].mean()

    eff = stat(m)
    n = len(m)
    lo = min(252, n // 4)
    null = np.empty(n_null)
    for i in range(n_null):
        s = int(rng.integers(lo, n - lo))
        null[i] = stat(np.roll(m, s))
    sd = null.std()
    if sgn > 0:
        p = lab.perm_p(eff, null, "greater")
    elif sgn < 0:
        p = lab.perm_p(eff, null, "less")
    else:
        p = lab.perm_p(eff, null, "two")
    mid = days[n // 2]
    halves = [stat(m & (days < mid)) if (m & (days < mid)).sum() >= 5 else np.nan,
              stat(m & (days >= mid)) if (m & (days >= mid)).sum() >= 5 else np.nan]
    want = sgn if sgn != 0 else np.sign(eff)
    same = all(np.isfinite(halves)) and all(np.sign(h) == want for h in halves)
    meaningful = meaningful_bp_day * horizon
    bound = abs(eff - null.mean()) + 1.96 * sd
    signed_ok = (sgn == 0) or (np.sign(eff) == sgn)
    if p < 0.05 and same and abs(eff) >= meaningful * 0.5 and signed_ok:
        v = "holds up"
    elif p < 0.05 and signed_ok:
        v = "partly"
    elif bound < meaningful:
        v = "ruled out"
    else:
        v = "not proven"
    res = {"days": int(m.sum()), "share_of_days": float(m[ok].mean()), "effect_bp": float(eff), "p": float(p),
           "null_mean": float(null.mean()), "null_sd": float(sd), "halves_bp": [float(h) for h in halves],
           "bound_bp": float(bound), "meaningful_bp": meaningful, "verdict": v}
    if sgn != 0:  # exploratory: largest effect in the claimed direction still compatible with the data
        res["claimed_direction_max_bp"] = float(sgn * (eff - null.mean()) + 1.96 * sd)
    if since:
        s = days >= pd.Timestamp(since)
        if (m & s).sum() >= 5:
            res["out_of_sample_bp"] = float(fwd[m & s & ok].mean() - fwd[~m & s & ok].mean())
            res["out_of_sample_days"] = int((m & s).sum())
    return res


def try_claim(claim: dict, X: pd.DataFrame, px: pd.Series, **kw) -> dict:
    mask = X.eval(claim["when"]).values.astype(bool)
    fwd = forward_bp(px, claim.get("horizon", 1))
    # forward return starts at the next close: a claim about day t is about the return from t-1 close to t close
    if claim.get("horizon", 1) >= 1:
        fwd = np.concatenate([[np.nan], fwd[:-1]]) if claim.get("same_day", True) else fwd
    out = judge(mask, fwd, X.index, claim.get("horizon", 1), claim.get("direction", "up"), claim.get("since"), **kw)
    return {**claim, **out}


# ------------------------------------------------------------------ checks

def _spans(rng, N, target):
    mask = np.zeros(N, bool)
    while mask.sum() < target:
        L = int(rng.integers(20, 300))
        st = int(rng.integers(0, N - L))
        mask[st:st + L] = True
    return mask


def calibration(X: pd.DataFrame, px: pd.Series, n: int = 500) -> dict:
    """H10.1: how often do claims with nothing behind them 'hold up'?

    random days            random days, 2-35% of the sample (the pre-registered wording)
    random spans           planet-like runs of 20-300 days
    random days-of-month   random calendar-date rules on the real market. NOT a clean null: many of these rules
                           overlap the turn of the month, which has a real effect
    ... , link broken      the same rules after shifting the market by 1+ years, so no calendar effect is left
    """
    days = X.index
    N = len(days)
    fwd = np.concatenate([[np.nan], forward_bp(px, 1)[:-1]])
    dom = X["dom"].values
    tom = X["tom"].values == 1
    rng = np.random.default_rng(11)
    out = {}
    overlap = []
    for kind in ("random days", "random spans", "random days-of-month", "random days-of-month, link broken"):
        v = []
        for _ in range(n):
            f = fwd
            if kind == "random days":
                mask = rng.random(N) < rng.uniform(0.02, 0.35)
            elif kind == "random spans":
                mask = _spans(rng, N, rng.uniform(0.15, 0.35) * N)
            else:
                mask = np.isin(dom, rng.choice(np.arange(1, 32), int(rng.integers(2, 9)), replace=False))
                if kind.endswith("broken"):
                    f = np.roll(fwd, int(rng.integers(252, N - 252)))
            r = judge(mask, f, days, 1, rng.choice(["up", "down"]), n_null=500, rng=rng)
            v.append(r["verdict"])
            if kind == "random days-of-month":
                overlap.append((r["verdict"] == "holds up", float(tom[mask].mean())))
        h = sum(x == "holds up" for x in v)
        ph = h + sum(x == "partly" for x in v)
        out[kind] = {"claims": n, "holds_up_rate": h / n, "p_below_05_rate": ph / n,
                     "upper_ci95_holds": float(stats.binomtest(h, n).proportion_ci().high)}
    o = pd.DataFrame(overlap, columns=["held", "tom_share"])
    out["tom_share_of_rule_days"] = {"rules that held up": float(o[o.held].tom_share.mean()), "the rest": float(o[~o.held].tom_share.mean())}
    return out


def power(X: pd.DataFrame, px: pd.Series, n: int = 200, bp: float = 10.0) -> dict:
    """H10.2: plant +bp/day on 25% of days; how often does the court find it (p < 0.05)?"""
    days = X.index
    N = len(days)
    base = np.concatenate([[np.nan], forward_bp(px, 1)[:-1]])
    rng = np.random.default_rng(12)
    res = {}
    for kind in ("scattered", "clustered"):
        found, held = 0, 0
        for _ in range(n):
            if kind == "scattered":
                mask = rng.random(N) < 0.25
            else:
                mask = np.zeros(N, bool)
                while mask.sum() < 0.25 * N:
                    L = int(rng.integers(20, 300))
                    s = int(rng.integers(0, N - L))
                    mask[s:s + L] = True
            fwd = base + np.where(mask, bp, 0.0)
            r = judge(mask, fwd, days, 1, "up", n_null=300, rng=rng)
            found += r["p"] < 0.05
            held += r["verdict"] == "holds up"
        res[kind] = {"planted_bp_day": bp, "share_of_days": 0.25, "detected_rate": found / n, "holds_up_rate": held / n}
    return res


KNOWN = [
    {"name": "Turn of month (last day + first 3)", "when": "tom == 1", "direction": "up", "expect": "pass"},
    {"name": "Full-moon days are weak", "when": "full_moon == 1", "direction": "down", "expect": "fail"},
    {"name": "Mercury retrograde is weak", "when": "mercury_retro == 1", "direction": "down", "expect": "fail"},
    {"name": "Diwali window (-2..+5 days) is strong", "when": "diwali_window == 1", "direction": "up", "expect": "fail"},
]

RETRIAL = [  # earlier 'No' verdicts across the repo, restated as day-level claims
    {"name": "New-moon days", "when": "new_moon == 1", "direction": "either", "source": "NIFTY_FINDINGS Moon"},
    {"name": "Waxing half of the lunar month", "when": "moon_phase < 4", "direction": "up", "source": "NIFTY_FINDINGS Moon"},
    {"name": "Eclipse days", "when": "eclipse == 1", "direction": "down", "source": "NIFTY_FINDINGS eclipses"},
    {"name": "Venus retrograde", "when": "venus_retro == 1", "direction": "down", "source": "NIFTY_FINDINGS retrogrades"},
    {"name": "Mars retrograde", "when": "mars_retro == 1", "direction": "down", "source": "NIFTY_FINDINGS retrogrades"},
    {"name": "Jupiter retrograde", "when": "jupiter_retro == 1", "direction": "down", "source": "NIFTY_FINDINGS retrogrades"},
    {"name": "Saturn retrograde", "when": "saturn_retro == 1", "direction": "down", "source": "NIFTY_FINDINGS retrogrades"},
    {"name": "Jupiter in its own/exalted signs (Sagittarius, Pisces, Cancer)", "when": "jupiter_sign in [8, 11, 3]", "direction": "up", "source": "ASTRO_LONG"},
    {"name": "Saturn in Pisces/Aries (sade-sati style 'bad Saturn')", "when": "saturn_sign in [11, 0]", "direction": "down", "source": "ASTRO_LONG"},
    {"name": "Moon in Rohini nakshatra (Astro creators)", "when": "nakshatra == 3", "direction": "up", "source": "ASTRO_CREATORS"},
    {"name": "Monday weakness", "when": "weekday == 0", "direction": "down", "source": "NIFTY_FINDINGS day of week"},
    {"name": "Wednesday strength", "when": "weekday == 2", "direction": "up", "source": "NIFTY_FINDINGS day of week"},
    {"name": "Sell in May (May-Oct weak)", "when": "month >= 5 and month <= 10", "direction": "down", "source": "NIFTY_FINDINGS month"},
    {"name": "September weakness", "when": "month == 9", "direction": "down", "source": "seasons-turns"},
    {"name": "December strength (Santa)", "when": "month == 12", "direction": "up", "source": "seasons-turns"},
    {"name": "Pre-Budget week strength (5 days before)", "when": "pre_budget == 1", "direction": "up", "source": "FLOW_CYCLES"},
    {"name": "RBI policy day direction", "when": "rbi == 1", "direction": "either", "source": "vol calendar (direction)"},
    {"name": "Day after FOMC direction", "when": "fomc_next == 1", "direction": "either", "source": "vol calendar (direction)"},
    {"name": "Day after a big fall bounces (prev < -200 bp)", "when": "prev_ret_bp < -200", "direction": "up", "source": "creator ideas (reversal)"},
    {"name": "Expiry day itself", "when": "exp_k == 0", "direction": "either", "source": "EXPIRY_EXPERIMENT"},
    {"name": "Day after monthly expiry", "when": "exp_k == 1", "direction": "up", "source": "EXPIRY_EXPERIMENT (exploratory candidate)"},
    {"name": "Gann: 1st, 15th of the month", "when": "dom in [1, 15]", "direction": "either", "source": "NIFTY_FINDINGS Gann"},
]


def export_js(X: pd.DataFrame, px: pd.Series, path: Path) -> None:
    """Compact data for the in-browser court: daily returns (bp, 1 decimal) and integer feature columns."""
    r = np.concatenate([[0.0], np.diff(np.log(px.values)) * 1e4])
    cols = ["weekday", "month", "year", "dom", "tdom", "tdom_end", "tom", "exp_k", "moon_phase", "nakshatra", "full_moon",
            "new_moon", "eclipse", "sun_sign", "mercury_sign", "venus_sign", "mars_sign", "jupiter_sign", "saturn_sign",
            "rahu_sign", "mercury_retro", "venus_retro", "mars_retro", "jupiter_retro", "saturn_retro", "budget", "rbi",
            "fomc_next", "cpi_next", "election", "diwali_window", "pre_budget"]
    data = {"market": "Sensex", "from": f"{X.index[0]:%Y-%m-%d}", "to": f"{X.index[-1]:%Y-%m-%d}",
            "dates": [f"{d:%Y-%m-%d}" for d in X.index], "ret_bp": [round(float(x), 1) for x in r],
            "f": {c: X[c].astype(int).tolist() for c in cols}}
    path.parent.mkdir(exist_ok=True)
    path.write_text("window.COURT = " + json.dumps(data, separators=(",", ":")) + ";\n")


def main() -> None:
    px = lab.sensex()
    X = features(px)
    res = {"market": "Sensex", "from": f"{X.index[0]:%Y-%m-%d}", "to": f"{X.index[-1]:%Y-%m-%d}"}
    res["H10_3_known"] = [try_claim(c, X, px) for c in KNOWN]
    for c in res["H10_3_known"]:
        print(f"  {c['name']:42s} {c['effect_bp']:+6.1f} bp  p {c['p']:.4f}  bound {c['bound_bp']:.1f}  halves {[round(h, 1) for h in c['halves_bp']]}  -> {c['verdict']}  (expected {c['expect']})")
    res["retrial"] = [try_claim(c, X, px) for c in RETRIAL]
    for c, a in zip(res["retrial"], lab.holm([c["p"] for c in res["retrial"]])):
        c["p_holm"] = float(a)
    for c in res["retrial"]:
        print(f"  {c['name']:62s} {c['effect_bp']:+6.1f} bp  p {c['p']:.4f}  holm {c['p_holm']:.3f}  bound {c['bound_bp']:5.1f}  claimed max {c.get('claimed_direction_max_bp', float('nan')):5.1f} -> {c['verdict']}")
    res["H10_1_calibration"] = calibration(X, px)
    for k, v in res["H10_1_calibration"].items():
        print("  calibration", k, v)
    res["H10_2_power"] = power(X, px)
    print("power", res["H10_2_power"])
    lab.save("cycle_court", res)
    export_js(X, px, lab.ROOT / "dashboard" / "data" / "court.js")


if __name__ == "__main__":
    main()
