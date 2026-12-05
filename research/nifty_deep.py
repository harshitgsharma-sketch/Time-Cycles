"""Nifty 50 deep dive: re-test past assumptions on 36 years of daily NSE data, look for price
patterns, test W.D. Gann's time and price rules, and test planetary cycles.

Data (from niftyindices.com, see research/README.md):
  data/nse/nifty50_close_daily.csv and nifty50_monthly_valuation.csv (research/nse_decode.py)
      daily close from 3 Jul 1990
      month-end P/E, P/B, dividend yield from Jan 1999
      month-end total return index from Jun 1999
  data/ephemeris_daily.csv, research/out/planet_events.csv  (research/ephemeris.py)

Nulls are chosen so the market's own behaviour is kept:
  - "state" tests (e.g. returns while Mercury is retrograde): the planet label series is
    circularly shifted against the return series (keeps volatility clustering and the
    label's own run lengths; only the alignment is broken).
  - "turning point" tests (Gann counts, anniversaries, events near turns): synthetic price
    paths from a block bootstrap of real daily returns (20-day blocks), with turns found by
    the same swing rule.
All p-values are two-sided unless stated. Holm correction is applied within each family.

Run: .venv/bin/python research/nifty_deep.py   -> research/out/results.json and a printed summary
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.analysis import NOMINAL, nominal_strength, spectrum, weekly_log  # noqa: E402
sys.path.insert(0, str(ROOT / "research"))
from cycles.stats import holm, spectral_test, band_strength, swings, regularity_p  # noqa: E402

OUT = ROOT / "research" / "out"
RNG = np.random.default_rng(2026)
N_SHIFT = 2000
N_PATHS = 400
SWING = 0.10            # a "turn" is a 10% swing high or low (log move)
BIG_SWING = 0.20


# ------------------------------------------------------------------ data

def _num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "").replace({"-": np.nan, "": np.nan}), errors="coerce")


def load():
    """Daily closes (1990–) and month-end P/E, P/B, dividend yield, TRI (1999–), from research/nse_decode.py."""
    px = pd.read_csv(ROOT / "data" / "nse" / "nifty50_close_daily.csv", index_col=0, parse_dates=True)
    px = px[px["close"] > 0]
    m = pd.read_csv(ROOT / "data" / "nse" / "nifty50_monthly_valuation.csv", index_col=0, parse_dates=True)
    return px, m[["pe", "pb", "dy"]].dropna(how="all"), m[["tri"]].dropna()


def load_eph():
    eph = pd.read_csv(ROOT / "data" / "ephemeris_daily.csv", index_col=0, parse_dates=True)
    ev = pd.read_csv(ROOT / "research" / "out" / "planet_events.csv", parse_dates=["date"])
    return eph, ev


# ------------------------------------------------------------- null tools

def shift_test(values, labels, stat, n=N_SHIFT, min_shift=250):
    """Circular-shift p-value: stat(values, labels) vs stat(values, roll(labels, k))."""
    values, labels = np.asarray(values, float), np.asarray(labels)
    obs = stat(values, labels)
    L = len(values)
    ks = RNG.integers(min_shift, L - min_shift, size=n)
    sims = np.array([stat(values, np.roll(labels, k)) for k in ks])
    return float(obs), float((np.sum(np.abs(sims) >= abs(obs)) + 1) / (n + 1)), sims


def perm_test(values, labels, stat, n=N_SHIFT):
    """Plain shuffle p-value (labels exchangeable)."""
    values, labels = np.asarray(values, float), np.asarray(labels)
    obs = stat(values, labels)
    sims = np.array([stat(values, RNG.permutation(labels)) for _ in range(n)])
    return float(obs), round(float((np.sum(np.abs(sims) >= abs(obs)) + 1) / (n + 1)), 4)


def diff_stat(v, lab):
    a, b = v[lab == 1], v[lab == 0]
    return a.mean() - b.mean() if len(a) and len(b) else 0.0


def spread_stat(v, lab):
    m = v.mean()
    return float(sum((lab == g).sum() * (v[lab == g].mean() - m) ** 2 for g in np.unique(lab)))


def boot_paths(r, n, block=20):
    """Block-bootstrap daily log-return paths (same length as r)."""
    L = len(r)
    nb = int(np.ceil(L / block))
    for _ in range(n):
        starts = RNG.integers(0, L - block, size=nb)
        yield np.concatenate([r[s:s + block] for s in starts])[:L]


def turns(close: pd.Series, move=SWING):
    return [(d, k) for d, k, _ in swings(close, move)]


# ---------------------------------------------------- 1. assumption audit

def audit_hurst(px):
    close = px["close"]
    out = {}
    for label, c in (("2007–2026 (Yahoo span used so far)", close[close.index >= "2007-09-17"]), ("1990–2026 (full NSE history)", close)):
        y = weekly_log(c).values
        spec = spectrum(y, n_surrogates=800, seed=7)
        global_bar = float(spec["family"][0])
        ratio = spec["power"] / spec["band95"]
        sur_ratio_max = {}
        rows = []
        # Local bar: a pre-named cycle only needs to beat the best random peak inside its own
        # -20%/+25% window, not across every period from 8 weeks to a third of the sample.
        sur_local = _local_bars(y, [n["weeks"] for n in NOMINAL])
        for nm in NOMINAL:
            s = nominal_strength(spec, nm["weeks"])
            rows.append({"cycle": nm["label"], "strength": round(s, 2), "global_bar": round(global_bar, 2),
                         "local_bar": round(sur_local[nm["weeks"]], 2),
                         "beats_local": bool(s > sur_local[nm["weeks"]]), "beats_global": bool(s > global_bar)})
        out[label] = {"weeks": len(y), "rows": rows}
    return out


def _local_bars(y, periods, n=600, seed=11):
    """95th percentile of the best random-walk peak ratio inside each nominal window."""
    from scipy.signal import lfilter, periodogram
    nfft = 8 * len(y)

    def pg(v):
        t = np.arange(len(v))
        v = v - np.polyval(np.polyfit(t, v, 1), t)
        return periodogram(v, window="hann", detrend=False, nfft=nfft)

    f, _ = pg(y)
    per = np.where(f > 0, 1 / np.where(f > 0, f, 1), np.inf)
    keep = (f > 0) & (per >= 8) & (f >= 3.0 / len(y))
    rng = np.random.default_rng(seed)
    r = np.diff(y)
    rc = r - r.mean()
    phi = float(np.clip(np.corrcoef(rc[:-1], rc[1:])[0, 1], -0.95, 0.95))
    e = rc[1:] - phi * rc[:-1]
    sur = np.empty((n, keep.sum()))
    for i in range(n):
        st = lfilter([1.0], [1.0, -phi], rng.choice(e, size=len(r) + 100))[100:] + r.mean()
        sur[i] = pg(np.concatenate([[0], np.cumsum(st)]))[1][keep]
    band = np.percentile(sur, 95, axis=0)
    P = per[keep]
    out = {}
    for w in periods:
        m = (P >= 0.8 * w) & (P <= 1.25 * w)
        out[w] = float(np.percentile((sur[:, m] / band[m]).max(axis=1), 95)) if m.any() else float("nan")
    return out


def audit_volatility_cycles(px):
    """Cycles might live in volatility rather than price: spectrum of weekly log realised volatility."""
    r = np.log(px["close"]).diff().dropna()
    wv = np.log(r.abs().resample("W-FRI").sum().replace(0, np.nan).dropna())
    res = spectral_test(wv.values, "ar1", n_sur=800, min_period=4, seed=21)
    peaks = [{"weeks": round(p["period"], 1), "ratio": round(p["ratio"], 2), "beats_strict": p["beats_family"]} for p in res["peaks"]]
    return {"strict_bar": round(res["family"], 2), "peaks": peaks,
            "hurst_windows": {nm["label"]: round(band_strength(res, 0.8 * nm["weeks"], 1.25 * nm["weeks"]), 2) for nm in NOMINAL}}


def audit_regular_lows(px):
    out = {}
    close = px["close"]
    r = np.log(close).diff().dropna().values
    for move in (SWING, BIG_SWING):
        lows = [d for d, k in turns(close, move) if k == "trough"]
        t = np.array([(d - close.index[0]).days for d in lows], float)
        gaps = np.diff(t) / 7
        cv = gaps.std() / gaps.mean()
        sims = []
        for path in boot_paths(r, 300):
            s = pd.Series(np.exp(np.concatenate([[0], np.cumsum(path)])), index=close.index)
            sl = [d for d, k in turns(s, move) if k == "trough"]
            if len(sl) >= 4:
                g = np.diff([(d - close.index[0]).days for d in sl])
                sims.append(g.std() / g.mean())
        out[f"{int(move * 100)}% lows"] = {"count": len(lows), "median_gap_weeks": round(float(np.median(gaps)), 1),
                                            "cv": round(float(cv), 2), "random_cv": round(float(np.median(sims)), 2),
                                            "p_more_regular": round(float(np.mean(np.array(sims) <= cv)), 3)}
    return out


# ---------------------------------------------------- 2. price patterns

def diwali_dates(eph_events, eph=None):
    """Lakshmi Puja (Muhurat trading) is on the Amavasya while the Sun is in sidereal Tula (Libra).
    Checked against 2016–2025 published dates (30 Oct 2016 … 21 Oct 2025)."""
    import math
    import ephem
    from ephemeris import lahiri
    nm = eph_events[(eph_events["event"] == "New moon")]
    out, seen = [], set()
    for x, pos in sorted(zip(nm["date"], nm["position"])):
        # exact moment of the new moon (stored as "HH:MM IST")
        t = x + pd.Timedelta(hours=int(pos[:2]), minutes=int(pos[3:5])) - pd.Timedelta(hours=5, minutes=30)
        sun = math.degrees(ephem.Ecliptic(ephem.Sun(ephem.Date(t.to_pydatetime())), epoch=ephem.Date(t.to_pydatetime())).lon)
        # Diwali ends the lunar month in which the Sun enters Tula: the first new moon with the Sun in Tula.
        if int(((sun - lahiri(t)) % 360) // 30) == 6 and x.year not in seen:
            out.append(x)
            seen.add(x.year)
    return out


ELECTION_RESULTS = ["1991-06-16", "1996-05-10", "1998-03-02", "1999-10-06", "2004-05-13", "2009-05-16", "2014-05-16", "2019-05-23", "2024-06-04"]


def _halves(index, split="2008-01-01"):
    """Two eras split at `split`, labelled by their years (default gives '1990–2007' and '2008–2026' for the Nifty)."""
    sp = pd.Timestamp(split)
    return {f"{index[0].year}–{sp.year - 1}": index < sp, f"{sp.year}–{index[-1].year}": index >= sp}


def patterns(px, eph_events, split="2008-01-01"):
    close = px["close"]
    r = np.log(close).diff().dropna() * 100
    res = {}
    n_years = (r.index[-1] - r.index[0]).days / 365.25

    # Drift, volatility, tails.
    res["basics"] = {"start": f"{close.index[0]:%Y-%m-%d}", "end": f"{close.index[-1]:%Y-%m-%d}", "days": int(len(r)),
                     "cagr_price_pct": round(float((close.iloc[-1] / close.iloc[0]) ** (1 / n_years) - 1) * 100, 2),
                     "daily_vol_pct": round(float(r.std()), 2), "skew": round(float(r.skew()), 2), "kurtosis": round(float(r.kurt()), 1),
                     "share_days_up": round(float((r > 0).mean()), 3)}

    # Momentum vs mean reversion at several horizons (autocorrelation of non-overlapping returns).
    ac = {}
    for lab, rule in (("daily", None), ("weekly", "W-FRI"), ("monthly", "ME"), ("quarterly", "QE"), ("yearly", "YE")):
        x = r if rule is None else r.resample(rule).sum()
        x = x.dropna()
        a = float(x.autocorr())
        ac[lab] = {"autocorr": round(a, 3), "n": int(len(x)), "se": round(1 / np.sqrt(len(x)), 3)}
    res["autocorrelation"] = ac

    # Volatility clustering: autocorrelation of |r|.
    res["vol_clustering"] = {f"lag {k}": round(float(r.abs().autocorr(k)), 3) for k in (1, 5, 20, 60, 250)}

    # Trend persistence: 12-month minus last-month momentum on the index itself, next-month return.
    m = close.resample("ME").last()
    mr = np.log(m).diff()
    mom = np.log(m.shift(1) / m.shift(12))
    df = pd.DataFrame({"mom": mom, "next": mr}).dropna()
    up = df[df["mom"] > 0]["next"].mean() * 1200
    dn = df[df["mom"] <= 0]["next"].mean() * 1200
    lab = (df["mom"] > 0).astype(int).values
    obs, p, _ = shift_test(df["next"].values, lab, diff_stat, min_shift=24)
    res["trend_filter"] = {"next_month_after_up_trend_pct_yr": round(float(up), 1), "after_down_trend_pct_yr": round(float(dn), 1),
                           "months": int(len(df)), "share_up_trend": round(float(lab.mean()), 2), "p": round(p, 3)}

    # Above/below 200-day average.
    ma = close.rolling(200).mean()
    above = (close.shift(1) > ma.shift(1)).reindex(r.index)
    vv = r[above.notna()]
    lab2 = above[above.notna()].astype(int).values
    obs2, p2, _ = shift_test(vv.values, lab2, diff_stat)
    vol_ab = (vv[lab2 == 1].std(), vv[lab2 == 0].std())
    res["ma200"] = {"above_pct_yr": round(float(vv[lab2 == 1].mean() * 250), 1), "below_pct_yr": round(float(vv[lab2 == 0].mean() * 250), 1),
                    "vol_above": round(float(vol_ab[0]), 2), "vol_below": round(float(vol_ab[1]), 2), "p": round(p2, 3)}

    # Calendar effects, 36 years. Calendar labels repeat on a fixed beat, so a circular shift would
    # mostly just rename the groups; these use a plain shuffle of labels instead, and every effect is
    # re-checked in each half (1990–2007, 2008–2026) because rule changes can create era-only effects.
    cal = {}
    dow = r.index.dayofweek.values
    mret = (np.log(m).diff() * 100).dropna()
    mon = mret.index.month.values
    winter = np.isin(mon, [11, 12, 1, 2, 3, 4]).astype(int)
    ym = r.index.to_period("M")
    pos = pd.Series(range(len(r)), index=r.index).groupby(ym).rank(method="first").values
    cnt = pd.Series(1, index=r.index).groupby(ym).transform("sum").values
    tom = ((pos <= 3) | (pos == cnt)).astype(int)
    dws = diwali_dates(eph_events)
    near = np.zeros(len(r), int)
    for d in dws:
        i = r.index.searchsorted(d)
        near[max(0, i - 5):i + 6] = 1
    halves = _halves(r.index, split)
    mhalves = _halves(mret.index, split)

    def run(vals, lab, stat, hv):
        _, p = perm_test(vals, lab, stat)
        out = {"p": p, "stat": round(float(stat(vals, lab)), 4)}
        for h, msk in hv.items():
            out[h] = {"stat": round(float(stat(vals[msk], lab[msk])), 4), "p": perm_test(vals[msk], lab[msk], stat, n=2000)[1]}
        return out

    cal["day_of_week"] = run(r.values, dow, spread_stat, halves)
    cal["day_of_week"]["means_pct"] = {d: round(float(r[dow == i].mean()), 3) for i, d in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri"])}
    cal["day_of_week"]["means_by_half"] = {h: {d: round(float(r[msk & (dow == i)].mean()), 3) for i, d in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri"])} for h, msk in halves.items()}
    cal["month_of_year"] = run(mret.values, mon, spread_stat, mhalves)
    cal["month_of_year"]["means_pct"] = {i: round(float(mret[mon == i].mean()), 2) for i in range(1, 13)}
    cal["sell_in_may"] = run(mret.values, winter, diff_stat, mhalves)
    cal["sell_in_may"]["note"] = "stat = winter minus summer, % per month"
    cal["turn_of_month"] = run(r.values, tom, diff_stat, halves)
    cal["turn_of_month"]["note"] = "stat = turn-of-month minus other days, % per day; last day + first 3 = 20% of days"
    cal["diwali_window"] = run(r.values, near, diff_stat, halves)
    cal["diwali_window"]["note"] = f"stat = ±5 trading days around Lakshmi Puja minus other days, % per day; {len(dws)} Diwalis"
    # Election results: 20 trading days before vs after.
    pre, post = [], []
    for d in ELECTION_RESULTS:
        i = r.index.searchsorted(pd.Timestamp(d))
        pre.append(float(r.iloc[max(0, i - 20):i].sum()))
        post.append(float(r.iloc[i:i + 20].sum()))
    cal["election_results"] = {"elections": len(ELECTION_RESULTS), "avg_20d_before_pct": round(np.mean(pre), 1), "avg_20d_after_pct": round(np.mean(post), 1),
                               "after_each": [round(x, 1) for x in post], "note": "9 events: descriptive only"}
    fam = ["day_of_week", "month_of_year", "sell_in_may", "turn_of_month", "diwali_window"]
    adj = holm([cal[k]["p"] for k in fam])
    for k, a in zip(fam, adj):
        cal[k]["p_adj"] = round(float(a), 3)
        cal[k]["p"] = round(float(cal[k]["p"]), 3)
    res["calendar"] = cal

    # Bull and bear phases (20% rule).
    tp = swings(close, BIG_SWING)
    legs = []
    for (d0, k0, v0), (d1, k1, v1) in zip(tp[:-1], tp[1:]):
        legs.append({"from": f"{d0:%Y-%m-%d}", "to": f"{d1:%Y-%m-%d}", "type": "bull" if k0 == "trough" else "bear",
                     "move_pct": round((v1 / v0 - 1) * 100, 1), "months": round((d1 - d0).days / 30.44, 1)})
    res["bull_bear_legs"] = legs
    b = [l for l in legs if l["type"] == "bull"]
    be = [l for l in legs if l["type"] == "bear"]
    res["bull_bear_summary"] = {"bulls": len(b), "median_bull_months": float(np.median([l["months"] for l in b])), "median_bull_gain": float(np.median([l["move_pct"] for l in b])),
                                "bears": len(be), "median_bear_months": float(np.median([l["months"] for l in be])), "median_bear_loss": float(np.median([l["move_pct"] for l in be]))}
    return res


# ------------------------------------------------------- 3. Gann tests

GANN_DAYS = [30, 45, 60, 90, 120, 144, 180, 225, 270, 315, 360]
FIB = [0.382, 0.618, 1.0, 1.618, 2.618]


def _gann_count_stat(dates, tol=3):
    """Share of turn-to-later-turn gaps (<= 400 days) that land within ±tol days of a Gann count."""
    t = np.array([(d - dates[0]).days for d in dates])
    hits = tot = 0
    for i in range(len(t)):
        g = t[i + 1:] - t[i]
        g = g[(g >= 25) & (g <= 400)]
        tot += len(g)
        hits += sum(np.min(np.abs(x - np.array(GANN_DAYS))) <= tol for x in g)
    return hits / tot if tot else np.nan


def _anniv_stat(dates, tol=7):
    """Share of turn pairs 1–10 years apart that are within ±tol days of an exact anniversary."""
    t = np.array([(d - dates[0]).days for d in dates], float)
    hits = tot = 0
    for i in range(len(t)):
        g = t[i + 1:] - t[i]
        g = g[(g >= 330) & (g <= 3660)]
        dev = np.abs(((g + 182.6) % 365.25) - 182.6)
        tot += len(g)
        hits += int((dev <= tol).sum())
    return hits / tot if tot else np.nan


def _season_stat(dates, tol=4):
    """Share of turns within ±tol days of an equinox or solstice (Mar 20, Jun 21, Sep 22, Dec 21)."""
    doy = np.array([d.dayofyear for d in dates])
    key = np.array([80, 172, 265, 355])
    dev = np.min(np.abs(((doy[:, None] - key[None, :]) + 182) % 365 - 182), axis=1)
    return float(np.mean(dev <= tol))


def _fib_stat(dates, tol=0.05):
    t = np.array([(d - dates[0]).days for d in dates], float)
    dur = np.diff(t)
    rat = dur[1:] / dur[:-1]
    return float(np.mean([np.min(np.abs(x / np.array(FIB) - 1)) <= tol for x in rat])) if len(rat) else np.nan


def _sq9_stat(prices):
    """Square of Nine: levels lie at (sqrt(P0) + k/4)^2, i.e. 45° steps are 0.25 in sqrt(price).
    Mean distance of sqrt(turn price)*4 from the nearest whole number (0 = on a level, 0.25 = random)."""
    x = np.sqrt(np.asarray(prices)) * 4
    return float(np.mean(np.abs(x - np.round(x))))


def gann(px):
    close = px["close"]
    lr = np.log(close).diff().dropna().values
    tp = swings(close, SWING)
    dates = [d for d, _, _ in tp]
    prices = [v for _, _, v in tp]
    stats = {"gann_time_counts": _gann_count_stat, "anniversaries": _anniv_stat, "equinox_solstice": _season_stat, "fibonacci_time": _fib_stat}
    obs = {k: f(dates) for k, f in stats.items()}
    obs["square_of_nine"] = _sq9_stat(prices)
    sims = {k: [] for k in obs}
    for path in boot_paths(lr, N_PATHS):
        # Start each synthetic path at the real starting level so price-level tests are comparable.
        s = pd.Series(close.iloc[0] * np.exp(np.concatenate([[0], np.cumsum(path)])), index=close.index)
        tps = swings(s, SWING)
        if len(tps) < 10:
            continue
        ds = [d for d, _, _ in tps]
        for k, f in stats.items():
            sims[k].append(f(ds))
        sims["square_of_nine"].append(_sq9_stat([v for _, _, v in tps]))
    out = {}
    for k in obs:
        s = np.array(sims[k], float)
        s = s[np.isfinite(s)]
        if k == "square_of_nine":   # Gann predicts *smaller* distance
            p = float((np.sum(s <= obs[k]) + 1) / (len(s) + 1))
        else:                       # Gann predicts *more* hits
            p = float((np.sum(s >= obs[k]) + 1) / (len(s) + 1))
        out[k] = {"observed": round(float(obs[k]), 4), "random_median": round(float(np.median(s)), 4), "p_one_sided": round(p, 3)}
    adj = holm([out[k]["p_one_sided"] for k in out])
    for k, a in zip(out, adj):
        out[k]["p_adj"] = round(float(a), 3)
    out["_turns"] = len(dates)
    out["_turn_list"] = [{"date": f"{d:%Y-%m-%d}", "kind": k, "level": round(v, 1)} for d, k, v in tp]
    return out


# ------------------------------------------------- 4. planetary tests

def planets(px, eph, ev, split="2008-01-01"):
    close = px["close"]
    r = (np.log(close).diff().dropna() * 100)
    e = eph.reindex(r.index)
    out = {"returns": {}, "volatility": {}, "turns": {}}
    states = {}

    # Moon.
    age = e["moon_age"].values
    states["Moon: new (±3.5d) vs full (±3.5d)"] = np.where((age < 3.5) | (age > 26.03), 1, np.where(np.abs(age - 14.77) < 3.5, 0, -1))
    states["Moon phase (8 parts)"] = ("multi", (np.floor(e["elongation"].values / 45) % 8).astype(int))
    # Retrogrades (daily motion < 0).
    for p in ["mercury", "venus", "mars", "jupiter", "saturn"]:
        mot = ((eph[p].diff() + 180) % 360 - 180).reindex(r.index).values
        states[f"{p.capitalize()} retrograde"] = (mot < 0).astype(int)
    # Sidereal signs of the slow movers.
    for p in ["jupiter", "saturn", "rahu"]:
        sid = (((e[p] - e["ayanamsa"]) % 360) // 30).astype(int).values
        states[f"{p.capitalize()} sidereal sign (12)"] = ("multi", sid)
    # Jupiter–Saturn angle (8 parts of their ~20-year synodic cycle).
    js = ((e["jupiter"] - e["saturn"]) % 360).values
    states["Jupiter–Saturn angle (8 parts)"] = ("multi", (js // 45).astype(int))
    # Eclipse windows ±3 trading days.
    ecl = ev[ev["detail"].fillna("").str.contains("eclipse")]["date"]
    win = np.zeros(len(r), int)
    for d in ecl:
        i = r.index.searchsorted(d)
        win[max(0, i - 3):i + 4] = 1
    states["Eclipse window (±3 days)"] = win

    for kind, vals in (("returns", r.values), ("volatility", np.abs(r.values))):
        for name, st in states.items():
            if isinstance(st, tuple):
                lab = st[1]
                obs, p, _ = shift_test(vals, lab, spread_stat)
                grp = {int(g): round(float(vals[lab == g].mean() * (250 if kind == "returns" else 1)), 2) for g in np.unique(lab)}
                out[kind][name] = {"p": p, "groups": grp, "type": "groups"}
            else:
                lab = np.asarray(st)
                m = lab >= 0
                obs, p, _ = shift_test(vals[m], lab[m], diff_stat)
                scale = 250 if kind == "returns" else 1
                out[kind][name] = {"p": p, "in_minus_out": round(float(obs * scale), 2), "share_of_days": round(float(lab[m].mean()), 3),
                                   "unit": "% per year" if kind == "returns" else "avg |daily move| %, difference"}
        adj = holm([v["p"] for v in out[kind].values()])
        for (k, v), a in zip(out[kind].items(), adj):
            v["p_adj"] = round(float(a), 3)
            v["p"] = round(float(v["p"]), 3)
            # Anything that looks interesting must show up in both halves of the sample.
            if v["p"] < 0.10:
                st = states[k]
                lab = np.asarray(st[1] if isinstance(st, tuple) else st)
                stat = spread_stat if isinstance(st, tuple) else diff_stat
                for h, msk in _halves(r.index, split).items():
                    mm = msk & (lab >= 0)
                    o, p_h, _ = shift_test(vals[mm], lab[mm], stat, n=1000)
                    v[h] = {"stat": round(float(o * (250 if kind == "returns" and stat is diff_stat else 1)), 3), "p": round(p_h, 3)}
                # Slow planets sit in similar months for years at a time, so they can pick up
                # calm or stormy years and seasons. Remove each year-month's own average first.
                vs = pd.Series(vals, index=r.index)
                resid = (vs - vs.groupby([vs.index.year, vs.index.month]).transform("mean")).values
                m_ = lab >= 0
                o, p_ym, _ = shift_test(resid[m_], lab[m_], stat, n=1000)
                v["year_month_adjusted"] = {"stat": round(float(o), 4), "p": round(p_ym, 3)}

    # Do 10% turns cluster near planetary events? Null: shift the event set by a random offset.
    tp = [d for d, _ in turns(close, SWING)]
    tdays = np.array([(d - close.index[0]).days for d in tp])
    span = (close.index[-1] - close.index[0]).days
    groups = {
        "Eclipses": ecl,
        "Mercury stations": ev[(ev["body"] == "mercury") & ev["event"].str.contains("station")]["date"],
        "Mars stations": ev[(ev["body"] == "mars") & ev["event"].str.contains("station")]["date"],
        "Jupiter & Saturn stations": ev[ev["body"].isin(["jupiter", "saturn"]) & ev["event"].str.contains("station")]["date"],
        "Slow-planet aspects (Jup/Sat/Ura/Nep/Plu)": ev[ev["body"].isin([f"{a}-{b}" for a in ["jupiter", "saturn", "uranus", "neptune"] for b in ["saturn", "uranus", "neptune", "pluto"]])]["date"],
        "Sun–Saturn aspects": ev[ev["body"] == "sun-saturn"]["date"],
        "New and full moons": ev[ev["event"].isin(["New moon", "Full moon"])]["date"],
    }
    tol = 5
    for name, dts in groups.items():
        e_days = np.array([(d - close.index[0]).days for d in dts])
        e_days = e_days[(e_days >= -30) & (e_days <= span + 30)]

        def share(offset):
            ed = (e_days + offset) % span
            return float(np.mean([np.min(np.abs(((ed - t) + span / 2) % span - span / 2)) <= tol for t in tdays]))
        obs = share(0)
        sims = np.array([share(o) for o in RNG.integers(30, span - 30, size=1000)])
        out["turns"][name] = {"events": int(len(e_days)), "share_turns_within_5d": round(obs, 3), "random_share": round(float(sims.mean()), 3),
                              "p_one_sided": round(float((np.sum(sims >= obs) + 1) / 1001), 3)}
    adj = holm([v["p_one_sided"] for v in out["turns"].values()])
    for v, a in zip(out["turns"].values(), adj):
        v["p_adj"] = round(float(a), 3)
    out["_turns"] = len(tp)
    return out


# ------------------------------------------------- 5. valuation

def valuation(pe, tri):
    m_t = tri["tri"].dropna().resample("ME").last()
    m_v = pe.resample("ME").last().reindex(m_t.index)
    v = pe
    out = {}
    for h in (1, 3, 5, 7):
        fwd = (m_t.shift(-12 * h) / m_t) ** (1 / h) - 1
        df = pd.concat([m_v, fwd.rename("fwd")], axis=1).dropna()
        row = {"months": int(len(df)), "independent_periods": round(len(df) / (12 * h), 1)}
        for c in ("pe", "pb", "dy"):
            x = df[c].clip(upper=80) if c == "pe" else df[c]
            rr = float(np.corrcoef(x, df["fwd"])[0, 1])
            # Block bootstrap (block = horizon) for an honest interval.
            L, b = len(df), 12 * h
            bs = []
            for _ in range(2000):
                idx = np.concatenate([np.arange(s, s + b) for s in RNG.integers(0, max(1, L - b), size=int(np.ceil(L / b)))])[:L]
                bs.append(np.corrcoef(x.values[idx], df["fwd"].values[idx])[0, 1])
            row[c] = {"corr": round(rr, 2), "ci95": [round(float(np.nanpercentile(bs, 2.5)), 2), round(float(np.nanpercentile(bs, 97.5)), 2)]}
        # Quintiles of P/E vs forward CAGR.
        q = pd.qcut(df["pe"], 5, labels=False)
        row["pe_quintiles"] = [{"pe_range": f"{df['pe'][q == i].min():.1f}–{df['pe'][q == i].max():.1f}", "fwd_cagr_pct": round(float(df["fwd"][q == i].mean() * 100), 1)} for i in range(5)]
        out[f"{h}y"] = row

    # Out of sample: rank of today's P/B within its own past only (no look-ahead) vs next 3y.
    pb = m_v["pb"]
    pct = pd.Series([pb.iloc[:i + 1].rank(pct=True).iloc[-1] if i >= 60 else np.nan for i in range(len(pb))], index=pb.index)
    fwd3 = (m_t.shift(-36) / m_t) ** (1 / 3) - 1
    d = pd.concat([pct.rename("pct"), fwd3.rename("f")], axis=1).dropna()
    out["oos_pb_percentile_vs_3y"] = {"corr": round(float(np.corrcoef(d["pct"], d["f"])[0, 1]), 2), "months": int(len(d)),
                                      "cheap_third_cagr": round(float(d["f"][d["pct"] < 1 / 3].mean() * 100), 1),
                                      "dear_third_cagr": round(float(d["f"][d["pct"] > 2 / 3].mean() * 100), 1)}
    # Does the valuation link hold in both halves of the start dates?
    fwd3 = (m_t.shift(-36) / m_t) ** (1 / 3) - 1
    d3 = pd.concat([m_v, fwd3.rename("f")], axis=1).dropna()
    out["halves_3y"] = {h: {c: round(float(np.corrcoef(d3[msk][c], d3[msk]["f"])[0, 1]), 2) for c in ("pe", "pb", "dy")} | {"months": int(msk.sum())}
                        for h, msk in (("starts 1999–2011", d3.index < "2012-01-01"), ("starts 2012–2023", d3.index >= "2012-01-01"))}
    # NSE moved index P/E from standalone to consolidated earnings in Apr 2021, which lowers P/E;
    # P/B and dividend yield also drift with India's rising return on equity and buybacks.
    last = v.dropna().iloc[-1]
    hist = v.dropna()
    out["now"] = {"date": f"{v.dropna().index[-1]:%Y-%m-%d}", "pe": float(last["pe"]), "pb": float(last["pb"]), "dy": float(last["dy"]),
                  "pe_percentile": round(float((hist["pe"] < last["pe"]).mean()), 2), "pb_percentile": round(float((hist["pb"] < last["pb"]).mean()), 2)}
    return out


# ------------------------------------------------------------- main

def upcoming(ev, start="2026-11-29", end="2027-12-31"):
    sel = ev[(ev["date"] >= start) & (ev["date"] <= end)]
    keep = sel[(sel["detail"].fillna("").str.contains("eclipse")) | sel["event"].str.contains("station")
               | (sel["body"].isin(["jupiter", "saturn", "rahu"]) & (sel["detail"] == "sidereal"))
               | sel["body"].isin(["jupiter-saturn", "jupiter-uranus", "jupiter-neptune", "jupiter-pluto", "saturn-uranus", "saturn-neptune", "saturn-pluto", "uranus-neptune", "uranus-pluto", "neptune-pluto"])]
    return [{"date": f"{r.date:%Y-%m-%d}", "body": r.body, "event": r.event, "detail": "" if pd.isna(r.detail) else r.detail} for r in keep.itertuples()]


def main():
    px, pe, tri = load()
    eph, ev = load_eph()
    results = {"data": {"price": [f"{px.index[0]:%Y-%m-%d}", f"{px.index[-1]:%Y-%m-%d}", int(len(px))],
                        "valuation": [f"{pe.index[0]:%Y-%m-%d}", f"{pe.index[-1]:%Y-%m-%d}", int(len(pe))],
                        "tri": [f"{tri.index[0]:%Y-%m-%d}", f"{tri.index[-1]:%Y-%m-%d}", int(len(tri))]}}
    steps = [("hurst_rerun", lambda: audit_hurst(px)), ("volatility_cycles", lambda: audit_volatility_cycles(px)),
             ("regular_lows", lambda: audit_regular_lows(px)), ("patterns", lambda: patterns(px, ev)),
             ("gann", lambda: gann(px)), ("planets", lambda: planets(px, eph, ev)), ("valuation", lambda: valuation(pe, tri)),
             ("upcoming_events", lambda: upcoming(ev))]
    only = set(sys.argv[1:])
    prev = {}
    if only and (OUT / "results.json").exists():
        prev = json.loads((OUT / "results.json").read_text())
    for k, f in steps:
        if only and k not in only:
            if k in prev:
                results[k] = prev[k]
            continue
        print(f"… {k}", flush=True)
        results[k] = f()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(results, indent=1, default=float))
    print(json.dumps({k: v for k, v in results.items() if k not in ("upcoming_events",)}, indent=1, default=float)[:20000])


if __name__ == "__main__":
    main()
