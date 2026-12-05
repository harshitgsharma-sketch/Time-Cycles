"""Rerun the repo's Nifty research on the five largest Nifty sectors (see research/SECTOR_FINDINGS.md).

Idea being tested: the Nifty mixes sectors, so patterns specific to one sector could cancel out in the index.
Each sector is tested two ways:
  - absolute: the sector index itself
  - relative: sector / Nifty, which removes the market-wide move and leaves only what is specific to the sector

Sectors (Yahoo): Bank Nifty (^NSEBANK, 2007-), Nifty IT (^CNXIT, 2007-), Nifty Energy (^CNXENERGY, 2011-),
Nifty FMCG (^CNXFMCG, 2011-), Nifty Auto (^CNXAUTO, 2011-). Financial services, IT, oil & gas/energy, FMCG and autos
are the five heaviest sector groups in the Nifty 50.

Test families, reusing the repo's own code and nulls:
  1. patterns (nifty_deep.patterns): autocorrelation, volatility clustering, trend filter, 200-day average,
     calendar (day of week, month of year, sell in May, turn of month, Diwali window)
  2. cycles (nifty_deep.audit_hurst / audit_volatility_cycles / audit_regular_lows): Hurst nominal cycles vs noise
  3. Gann (nifty_deep.gann): time counts, anniversaries, seasons, Fibonacci time, Square of Nine
  4. planets (nifty_deep.planets): Moon, retrogrades, slow-planet signs, eclipses, turns near planetary events
  5. creator ideas (creator_ideas): RSI regimes, volatility squeeze, short-horizon analogs
  6. astrology (astro_claims, astro_long): Moon nakshatra, Bayer's Venus rule, 13 slow-planet rules
  7. Armstrong ECM turn dates (creator_cycles.test_ecm)
  8. new, sector-only: industry momentum across the five sectors, and out-of-sample month-of-year seasonality

Every p-value is collected into research/out/sector_tests.csv. Holm and Benjamini-Hochberg corrections are applied
across the whole grid, because testing 5 sectors x 2 versions multiplies the chance of flukes.

    .venv/bin/python research/sector_deep.py      (~5-10 min)  -> research/out/sector_deep.json, sector_tests.csv
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from cycles.sources import yahoo_daily  # noqa: E402
from cycles.stats import holm  # noqa: E402
import nifty_deep as ND  # noqa: E402
import creator_ideas as CI  # noqa: E402
import astro_claims as AC  # noqa: E402
import astro_long as AL  # noqa: E402
import creator_cycles as CC  # noqa: E402

OUT = ROOT / "research" / "out"
SECTORS = {"Bank": "^NSEBANK", "IT": "^CNXIT", "Energy": "^CNXENERGY", "FMCG": "^CNXFMCG", "Auto": "^CNXAUTO"}
RNG = np.random.default_rng(55)
ROWS: list[dict] = []


def add(sector, version, family, test, p, effect=None, note=""):
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return
    ROWS.append({"sector": sector, "version": version, "family": family, "test": test, "p": float(p),
                 "effect": effect, "note": note})


def load() -> tuple[dict, pd.Series]:
    nifty = yahoo_daily("^NSEI", start="2007-01-01").dropna()
    sec = {}
    for k, s in SECTORS.items():
        x = yahoo_daily(s, start="2007-01-01").dropna()
        x = x[x > 0]
        sec[k] = x
    return sec, nifty


def midpoint(index) -> str:
    return f"{index[len(index) // 2]:%Y-%m-01}"


# ------------------------------------------------------------------ families

def fam_patterns(name, ver, close, ev):
    res = ND.patterns(pd.DataFrame({"close": close}), ev, split=midpoint(close.index))
    ac = res["autocorrelation"]
    for lab in ("daily", "weekly", "monthly"):
        a = ac[lab]
        z = a["autocorr"] / a["se"]
        from scipy.stats import norm
        add(name, ver, "patterns", f"autocorrelation {lab}", 2 * (1 - norm.cdf(abs(z))), a["autocorr"])
    add(name, ver, "patterns", "trend filter (12-1 month momentum)", res["trend_filter"]["p"],
        f"{res['trend_filter']['next_month_after_up_trend_pct_yr']} vs {res['trend_filter']['after_down_trend_pct_yr']} %/yr")
    add(name, ver, "patterns", "above/below 200-day average (returns)", res["ma200"]["p"],
        f"{res['ma200']['above_pct_yr']} vs {res['ma200']['below_pct_yr']} %/yr")
    for k, v in res["calendar"].items():
        if "p" in v:
            eras = {h: v[h] for h in v if isinstance(v.get(h), dict) and "p" in v[h]}
            add(name, ver, "calendar", k.replace("_", " "), v["p"], v.get("stat"),
                "; ".join(f"{h} stat {e['stat']} p {e['p']:.2f}" for h, e in eras.items()))
    return res


def fam_cycles(name, close):
    px = pd.DataFrame({"close": close})
    out = {}
    h = ND.audit_hurst(px)
    full = list(h.values())[-1]
    for row in full["rows"]:
        add(name, "absolute", "cycles", f"Hurst {row['cycle']} beats its local noise bar", 0.04 if row["beats_local"] else 0.5,
            row["strength"], f"local bar {row['local_bar']}, global bar {row['global_bar']}; p coded 0.04 if it beats the 95% bar")
    out["hurst"] = full
    vc = ND.audit_volatility_cycles(px)
    out["volatility_cycles"] = vc
    add(name, "absolute", "cycles", "any volatility cycle beats the strict bar", 0.04 if any(p["beats_strict"] for p in vc["peaks"]) else 0.5)
    rl = ND.audit_regular_lows(px)
    out["regular_lows"] = rl
    for k, v in rl.items():
        if isinstance(v, dict) and "p_more_regular" in v:
            add(name, "absolute", "cycles", f"regular spacing of lows ({k})", v["p_more_regular"], v["cv"], f"random cv {v['random_cv']}")
    return out


def fam_gann(name, close):
    g = ND.gann(pd.DataFrame({"close": close}))
    for k, v in g.items():
        if isinstance(v, dict) and "p_one_sided" in v:
            add(name, "absolute", "gann", k.replace("_", " "), v["p_one_sided"], v["observed"], f"random median {v['random_median']}")
    return {k: v for k, v in g.items() if k != "_turn_list"}


def fam_planets(name, close, eph, ev):
    pl = ND.planets(pd.DataFrame({"close": close}), eph, ev, split=midpoint(close.index))
    for kind in ("returns", "volatility"):
        for k, v in pl[kind].items():
            add(name, "absolute", "planets", f"{k} ({kind})", v["p"], v.get("in_minus_out", None))
    for k, v in pl["turns"].items():
        add(name, "absolute", "planets", f"turns near {k}", v["p_one_sided"], v["share_turns_within_5d"], f"random {v['random_share']}")
    return pl


def fam_creator(name, close):
    out = {}
    r = CI.test_rsi(close)
    out["rsi"] = r
    for state, v in r.items():
        if isinstance(v, dict) and v.get("p") is not None:
            add(name, "absolute", "creator ideas", f"RSI {state}", v["p"], v.get("edge_pct"), f"halves {v.get('halves_edge_pct')}")
    s = CI.test_squeeze(close)
    out["squeeze"] = s
    add(name, "absolute", "creator ideas", "volatility squeeze -> bigger moves", s.get("p_move"), s.get("next20_move_size_vs_normal"))
    a = CI.test_analogs(close)
    out["analogs"] = a
    for k, v in a.items():
        if isinstance(v, dict) and "p" in v:
            add(name, "absolute", "creator ideas", f"analogs {k}", v["p"], v.get("rank_corr"))
    return out


def fam_astro(name, close, sk, rules):
    out = {"nakshatra": AC.test_nakshatra(close, name), "venus": AC.test_venus(close, name)}
    add(name, "absolute", "astrology", "Moon nakshatra (27 groups)", out["nakshatra"]["p_F"])
    add(name, "absolute", "astrology", "Moon nakshatra, best 9 out of sample", out["nakshatra"]["p_oos"],
        out["nakshatra"]["oos_best9_minus_rest_bp_per_day"])
    add(name, "absolute", "astrology", "Bayer's Venus latitude rule", out["venus"]["p"], out["venus"]["move_ratio_event_vs_other"])
    m = close.resample("MS").last().dropna()
    out["slow_rules"] = {}
    for rn, (on, sign, _) in rules.items():
        t = AL.test_rule(on, m, sign, 0.20)
        e = AL.episode_test(on, m, sign)
        out["slow_rules"][rn] = {"all_months": t, "episodes": e}
        if "p6m" in t:
            add(name, "absolute", "astrology", f"{rn} (6m return)", t["p6m"], f"{t['ret6m_on']} vs {t['ret6m_off']}")
        if "p_binom" in e:
            add(name, "absolute", "astrology", f"{rn} (episodes)", e["p_binom"], e["share_right"])
    ecm = CC.test_ecm(close, name)
    out["ecm"] = ecm
    add(name, "absolute", "astrology", "Armstrong ECM dates: turn within 1 month", ecm["p_turn"], ecm["turn_within_1m"])
    add(name, "absolute", "astrology", "Armstrong ECM dates: move size", ecm["p_move"], ecm["next_3m_abs_move"])
    return out


# ------------------------------------------------------------------ sector-only tests

def industry_momentum(sec: dict, nifty: pd.Series) -> dict:
    """Each month, rank the five sectors by their past L-month return; next month, top minus bottom sector.
    Null: the ranking replaced by a random order each month (5,000 draws). Also the top-two-minus-bottom-two."""
    m = pd.DataFrame({k: v.resample("ME").last() for k, v in sec.items()}).dropna()
    r = np.log(m).diff()
    out = {}
    for L in (1, 3, 6, 12):
        past = np.log(m / m.shift(L))
        nxt = r.shift(-1)
        ok = past.notna().all(axis=1) & nxt.notna().all(axis=1)
        P, N = past[ok].values, nxt[ok].values
        order = np.argsort(-P, axis=1)
        top, bot = N[np.arange(len(N)), order[:, 0]], N[np.arange(len(N)), order[:, -1]]
        spread = float(np.mean(top - bot))
        null = []
        for _ in range(5000):
            o = np.array([RNG.permutation(5) for _ in range(len(N))])
            null.append(np.mean(N[np.arange(len(N)), o[:, 0]] - N[np.arange(len(N)), o[:, -1]]))
        null = np.array(null)
        p = float((np.sum(null >= spread) + 1) / (len(null) + 1))
        half = len(N) // 2
        h1 = float(np.mean((top - bot)[:half])) * 1200
        h2 = float(np.mean((top - bot)[half:])) * 1200
        out[f"{L}m"] = {"months": int(len(N)), "top_minus_bottom_pct_yr": round(spread * 1200, 1), "p_one_sided": round(p, 4),
                        "first_half_pct_yr": round(h1, 1), "second_half_pct_yr": round(h2, 1),
                        "share_months_top_beats_bottom": round(float(np.mean(top > bot)), 2)}
        add("all five", "relative", "sector rotation", f"momentum: top minus bottom sector, past {L}m", p, round(spread * 1200, 1),
            f"halves {h1:+.1f} / {h2:+.1f} %/yr")
    return out


def seasonality_oos(sec: dict, nifty: pd.Series) -> dict:
    """Out-of-sample month-of-year test: rank months by each sector's relative return in the first half,
    then check whether the best 3 months beat the worst 3 in the second half (pooled across sectors).
    Null: month labels shuffled within each year of the second half."""
    out, pooled_real, pooled_null = {}, [], np.zeros(5000)
    for k, v in sec.items():
        rel = (np.log(v.resample("ME").last()) - np.log(nifty.resample("ME").last())).diff().dropna()
        half = rel.index[len(rel) // 2]
        a, b = rel[rel.index < half], rel[rel.index >= half]
        rank = a.groupby(a.index.month).mean().sort_values()
        best, worst = rank.index[-3:], rank.index[:3]
        bm = b.index.month
        real = b[np.isin(bm, best)].mean() - b[np.isin(bm, worst)].mean()
        nulls = []
        vals = b.values
        yrs = b.index.year.values
        for i in range(5000):
            mm = bm.values.copy()
            for y in np.unique(yrs):
                idx = np.where(yrs == y)[0]
                mm[idx] = RNG.permutation(mm[idx])
            nulls.append(vals[np.isin(mm, best)].mean() - vals[np.isin(mm, worst)].mean())
        nulls = np.array(nulls)
        p = float((np.sum(nulls >= real) + 1) / 5001)
        out[k] = {"best_months_first_half": [int(x) for x in best], "worst_months_first_half": [int(x) for x in worst],
                  "second_half_best_minus_worst_pct_per_month": round(float(real) * 100, 2), "p_one_sided": round(p, 3)}
        add(k, "relative", "calendar", "month-of-year, out of sample (best 3 vs worst 3)", p, round(float(real) * 100, 2))
        pooled_real.append(real)
        pooled_null += nulls
    pr = float(np.mean(pooled_real))
    out["pooled"] = {"mean_pct_per_month": round(pr * 100, 2), "p_one_sided": round(float((np.sum(pooled_null / 5 >= pr) + 1) / 5001), 3)}
    return out


def main():
    sec, nifty = load()
    eph, ev = ND.load_eph()
    sk = AL.sky_monthly("2006-01-01", "2028-12-01")
    rules = AL.rules(sk)
    res = {"data": {k: [f"{v.index[0]:%Y-%m-%d}", f"{v.index[-1]:%Y-%m-%d}", int(len(v))] for k, v in sec.items()}, "sectors": {}}
    for name, close in sec.items():
        print(f"… {name}", flush=True)
        rel = (close / nifty.reindex(close.index).ffill()).dropna()
        r = {"patterns_absolute": fam_patterns(name, "absolute", close, ev),
             "patterns_relative": fam_patterns(name, "relative", rel, ev),
             "cycles": fam_cycles(name, close), "gann": fam_gann(name, close),
             "planets": fam_planets(name, close, eph, ev), "creator_ideas": fam_creator(name, close),
             "astrology": fam_astro(name, close, sk, rules)}
        res["sectors"][name] = r
    print("… cross-sector", flush=True)
    res["industry_momentum"] = industry_momentum(sec, nifty)
    res["seasonality_oos"] = seasonality_oos(sec, nifty)

    df = pd.DataFrame(ROWS)
    df["p_holm_all"] = holm(df["p"].values)
    # Benjamini-Hochberg false discovery rate
    order = np.argsort(df["p"].values)
    m = len(df)
    bh = np.empty(m)
    run = 1.0
    for rank, i in reversed(list(enumerate(order, start=1))):
        run = min(run, df["p"].values[i] * m / rank)
        bh[i] = run
    df["q_bh"] = bh
    df = df.sort_values("p")
    df.to_csv(OUT / "sector_tests.csv", index=False)
    res["summary"] = {"tests": int(m), "p_below_0.05": int((df["p"] < 0.05).sum()), "expected_by_chance": round(m * 0.05, 1),
                      "p_below_0.01": int((df["p"] < 0.01).sum()), "expected_by_chance_0.01": round(m * 0.01, 1),
                      "survive_holm": int((df["p_holm_all"] < 0.05).sum()), "survive_bh_q10": int((df["q_bh"] < 0.10).sum()),
                      "by_family": df.groupby("family")["p"].agg(lambda s: f"{(s < 0.05).sum()}/{len(s)}").to_dict()}
    (OUT / "sector_deep.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["summary"], indent=1))
    print(df.head(30)[["sector", "version", "family", "test", "p", "q_bh", "effect", "note"]].to_string(max_colwidth=60))


if __name__ == "__main__":
    main()
