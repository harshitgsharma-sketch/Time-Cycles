"""Long-horizon (1 month to 2 years) financial-astrology rules, tested on 150 years of US stocks and on Indian indices.

Rules come from the creators in research/ASTRO_LONG.md. Each is turned into a monthly on/off state (planet positions on
the 15th of each month, Lahiri sidereal zodiac for Vedic rules, tropical for Western ones) and tested on:
  - forward price return over the next 1, 3, 6 and 12 months
  - "crash hit": a fall of at least 15% (S&P) or 20% (Sensex/Nifty) from the month's close at any time in the next 6 months
Null: the rule's monthly on/off series is rotated by a random offset of at least 2 years (keeps how long and how often
the rule is on, and the market's own booms and busts), 2,000 draws. p = share of rotations at least as extreme in the
direction the creator claims (bearish rules: lower return, more crashes). Holm correction across the rules for the
pre-chosen main test (6-month return).

Data: Shiller S&P composite monthly (1871-2023) extended with Yahoo ^GSPC; Yahoo ^BSESN (Sensex, Jul 1997-);
Yahoo ^NSEI (Nifty, Sep 2007-); Yahoo ^CNXMETAL (Nifty Metal, 2011-) and World Bank copper (1960-) for the metals rule.

    .venv/bin/python research/astro_long.py      -> research/out/astro_long.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import ephem
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from cycles import sources as S  # noqa: E402
from ephemeris import lahiri, mean_node  # noqa: E402

RNG = np.random.default_rng(1871)
N_NULL = 2000
OUT = ROOT / "research" / "out" / "astro_long.json"
BODIES = {"mars": ephem.Mars, "jupiter": ephem.Jupiter, "saturn": ephem.Saturn,
          "uranus": ephem.Uranus, "neptune": ephem.Neptune, "pluto": ephem.Pluto}


# ------------------------------------------------------------------ sky, monthly

def sky_monthly(start="1870-01-01", end="2028-12-01") -> pd.DataFrame:
    rows = []
    for d in pd.date_range(start, end, freq="MS"):
        t = d + pd.Timedelta(days=14)
        w = ephem.Date(t.to_pydatetime())
        w2 = ephem.Date((t + pd.Timedelta(days=1)).to_pydatetime())
        row = {"date": d}
        for n, cls in BODIES.items():
            row[n] = math.degrees(ephem.Ecliptic(cls(w), epoch=w).lon) % 360
            nxt = math.degrees(ephem.Ecliptic(cls(w2), epoch=w2).lon) % 360
            row[n + "_rx"] = ((nxt - row[n] + 540) % 360 - 180) < 0
        row["rahu"] = mean_node(t)
        row["ayan"] = lahiri(t)
        rows.append(row)
    return pd.DataFrame(rows).set_index("date")


def sep(a, b):
    return np.abs((a - b + 180) % 360 - 180)


def rules(sk: pd.DataFrame) -> dict[str, tuple[pd.Series, int, str]]:
    sid = {p: (sk[p] - sk["ayan"]) % 360 for p in ["mars", "jupiter", "saturn", "rahu"]}
    sign = {p: (v // 30).astype(int) for p, v in sid.items()}
    ketu_sign = (sign["rahu"] + 6) % 12
    nak = {p: (v // (360 / 27)).astype(int) for p, v in sid.items()}
    def sixeight(a, b):
        d = (a - b) % 12
        return d.isin([5, 7])
    def kendra(a, b):
        return ((a - b) % 3) == 0
    hard = lambda a, b, orb=8: (sep(sk[a], sk[b]) < orb) | (np.abs(sep(sk[a], sk[b]) - 90) < orb) | (sep(sk[a], sk[b]) > 180 - orb)
    out = {
        # name: (monthly bool series, claimed sign: -1 bearish / +1 bullish, source)
        "Jupiter in a Ketu nakshatra (Ashwini, Magha, Mula)": (nak["jupiter"].isin([0, 9, 18]), -1, "Astro Naresh, AstroKapoor"),
        "Rahu in Dhanishta nakshatra": (nak["rahu"] == 22, -1, "KP (Krish Murali Eswar), AstroKapoor"),
        "Jupiter and Saturn in 6/8 signs (shadashtak)": (sixeight(sign["jupiter"], sign["saturn"]), -1, "Astro Naresh, AstroKapoor"),
        "Saturn and Ketu in 6/8 signs": (sixeight(sign["saturn"], ketu_sign), -1, "Astro Naresh (1992 study)"),
        "Mars and Saturn in 6/8 signs": (sixeight(sign["mars"], sign["saturn"]), -1, "Astro Naresh (Khappar yog, metals)"),
        "Saturn in a kendra to the Rahu-Ketu axis": (kendra(sign["saturn"], sign["rahu"]), -1, "Astro Naresh ('malefics in kendra')"),
        "Mars with Rahu (same sign, Angarak yog)": (sign["mars"] == sign["rahu"], -1, "AstroKapoor"),
        "Jupiter-Saturn conjunction (within 15 deg)": (pd.Series(sep(sk["jupiter"], sk["saturn"]) < 15, index=sk.index), -1, "Astro Naresh (2000)"),
        "Saturn-Neptune conjunction or hard aspect (8 deg)": (pd.Series(hard("saturn", "neptune"), index=sk.index), -1, "Merriman/Giani, Skinner"),
        "Saturn-Uranus hard aspect (8 deg)": (pd.Series(hard("saturn", "uranus"), index=sk.index), -1, "Merriman, Skinner"),
        "Jupiter-Uranus hard aspect (8 deg)": (pd.Series(hard("jupiter", "uranus"), index=sk.index), -1, "Merriman"),
        "Saturn retrograde": (sk["saturn_rx"].astype(bool), -1, "general; +1 for metals (Astro Naresh)"),
        "Saturn's 15-year 'rally half' (sidereal Libra to Aries)": (None, +1, "Chariot Palmistry (30-year Saturn cycle)"),
    }
    # Saturn half-cycle: rally from entry into sidereal Libra (6) until entry into Aries (0)
    s = sign["saturn"].values
    state, cur = [], None
    for x in s:
        if x == 6:
            cur = True
        elif x == 0:
            cur = False
        state.append(bool(cur) if cur is not None else False)
    out["Saturn's 15-year 'rally half' (sidereal Libra to Aries)"] = (pd.Series(state, index=sk.index), +1, out["Saturn's 15-year 'rally half' (sidereal Libra to Aries)"][2])
    return out


# ------------------------------------------------------------------ markets

def markets() -> dict[str, pd.Series]:
    sh = S.shiller_monthly()["price"].dropna()
    g = S.yahoo_daily("^GSPC", start="1950-01-01").resample("MS").mean()
    sp = pd.concat([sh, g[g.index > sh.index[-1]]])
    sx = S.yahoo_daily("^BSESN", start="1997-01-01").resample("MS").last().dropna()
    nf = S.yahoo_daily("^NSEI", start="2007-01-01").resample("MS").last().dropna()
    return {"S&P 500 (1871-)": sp, "Sensex (1997-)": sx, "Nifty (2007-)": nf}


def fwd_stats(px: pd.Series, crash: float):
    lp = np.log(px.values)
    n = len(lp)
    f = {h: np.full(n, np.nan) for h in (1, 3, 6, 12)}
    for h in f:
        f[h][:-h] = lp[h:] - lp[:-h]
    cr = np.full(n, np.nan)
    for i in range(n - 6):
        cr[i] = float(np.min(lp[i + 1:i + 7]) - lp[i] <= math.log(1 - crash))
    return f, cr


def test_rule(on: pd.Series, px: pd.Series, sign: int, crash: float) -> dict:
    on = on.reindex(px.index).fillna(False).astype(bool).values
    if on.sum() < 6 or (~on).sum() < 6:
        return {"n_on_months": int(on.sum()), "note": "too few months"}
    f, cr = fwd_stats(px, crash)
    n = len(on)
    shifts = RNG.integers(24, n - 24, N_NULL)
    res = {"n_on_months": int(on.sum()), "share_on": round(float(on.mean()), 3),
           "episodes": int((np.diff(on.astype(int)) == 1).sum() + on[0])}
    for h in (1, 3, 6, 12):
        x = f[h]
        def gap(o):
            m = ~np.isnan(x)
            return np.nanmean(x[o & m]) - np.nanmean(x[~o & m])
        real = gap(on)
        null = np.array([gap(np.roll(on, k)) for k in shifts])
        p = float(np.mean(null <= real)) if sign < 0 else float(np.mean(null >= real))
        res[f"ret{h}m_on"] = round(float(np.expm1(np.nanmean(x[on]))) * 100, 2)
        res[f"ret{h}m_off"] = round(float(np.expm1(np.nanmean(x[~on]))) * 100, 2)
        res[f"p{h}m"] = round(p, 3)
    m = ~np.isnan(cr)
    real_c = np.mean(cr[on & m]) - np.mean(cr[~on & m])
    null_c = np.array([np.mean(cr[np.roll(on, k) & m]) - np.mean(cr[~np.roll(on, k) & m]) for k in shifts])
    res["crash6m_on"] = round(float(np.mean(cr[on & m])) * 100, 1)
    res["crash6m_off"] = round(float(np.mean(cr[~on & m])) * 100, 1)
    res["p_crash"] = round(float(np.mean(null_c >= real_c)) if sign < 0 else float(np.mean(null_c <= real_c)), 3)
    # first and second half stability (main test: 6-month return)
    half = n // 2
    for lab, sl in (("first_half", slice(0, half)), ("second_half", slice(half, n))):
        o, x = on[sl], f[6][sl]
        mm = ~np.isnan(x)
        res[f"gap6m_{lab}"] = round(float((np.nanmean(x[o & mm]) - np.nanmean(x[~o & mm])) * 100), 2) if (o & mm).sum() > 3 else None
    return res


def episode_test(on: pd.Series, px: pd.Series, sign: int, h: int = 6) -> dict:
    """Sturdier check: one observation per episode (the h-month return from the month the rule switches on),
    compared with the share of all months followed by a fall. Avoids counting one long episode many times."""
    from scipy.stats import binomtest
    on = on.reindex(px.index).fillna(False).astype(bool)
    lp = np.log(px)
    f = (lp.shift(-h) - lp).dropna()
    starts = [d for d in on.index[on & ~on.shift(1, fill_value=False)] if d in f.index]
    if len(starts) < 3:
        return {"episodes": len(starts), "note": "too few"}
    r = f.loc[starts]
    base_down = float((f < 0).mean())
    k = int((r < 0).sum()) if sign < 0 else int((r > 0).sum())
    p_claim = base_down if sign < 0 else 1 - base_down
    return {"episodes": len(starts), "share_right": round(k / len(starts), 2), "base_rate": round(p_claim, 2),
            "mean_ret": round(float(np.expm1(r.mean())) * 100, 1), "all_months_mean": round(float(np.expm1(f.mean())) * 100, 1),
            "p_binom": round(float(binomtest(k, len(starts), p_claim, alternative="greater").pvalue), 3)}


def holm(ps: dict[str, float]) -> dict[str, float]:
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m, out, run = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, p * (m - i)))
        out[k] = round(run, 3)
    return out


def metals_test(sk: pd.DataFrame) -> dict:
    rx = sk["saturn_rx"].astype(bool)
    out = {}
    try:
        mt = S.yahoo_daily("^CNXMETAL", start="2011-01-01").resample("MS").last().dropna()
        nf = S.yahoo_daily("^NSEI", start="2011-01-01").resample("MS").last().dropna()
        rel = (mt / nf.reindex(mt.index)).dropna()
        out["Nifty Metal"] = test_rule(rx, mt, +1, 0.20)
        out["Nifty Metal relative to Nifty"] = test_rule(rx, rel, +1, 0.15)
    except Exception as e:  # noqa: BLE001
        out["Nifty Metal"] = {"error": str(e)}
    S.pinksheet_indices()
    d = pd.read_excel(S.DATA_DIR / "wb_pinksheet.xlsx", sheet_name="Monthly Prices", header=None)
    hdr = d.iloc[4].astype(str)
    col = [c for c in d.columns if hdr[c].strip().lower().startswith("copper")][0]
    body = d[d[0].astype(str).str.match(r"^\d{4}M\d{2}$")]
    cu = pd.Series(pd.to_numeric(body[col], errors="coerce").values,
                   index=pd.to_datetime(body[0].str.replace("M", "-") + "-01")).dropna()
    out["Copper (World Bank, 1960-)"] = test_rule(rx, cu, +1, 0.20)
    return out


LONG_CALLS = [
    # who, when made, claim, start, end (None = still open), kind: "down"/"up"/"fall:<pct>"
    ("Astro Naresh", "2025-04-03", "Jupiter at 'double speed': the market will race in 2025", "2025-04-02", "2025-12-31", "up"),
    ("Astro Naresh", "2025-04-14", "'33 years of research': markets crash again from October 2025", "2025-09-30", "2026-03-31", "fall:10"),
    ("Astro Naresh", "2025-09-20", "Be careful in the market, October-December 2025", "2025-09-30", "2025-12-31", "down"),
    ("Astro Naresh", "2025-10-08", "May 2026 is the most dangerous month", "2026-04-30", "2026-05-29", "down"),
    ("Astro Naresh", "2025-07-19 / 2025-11-06 / 2026-09-07", "Jupiter in Ketu's nakshatra: a 2008-like crash from Nov 2026 to Mar 2027, start of a 6-year depression", "2026-10-30", "2027-03-31", "fall:20"),
    ("AstroKapoor (Prashant Kapoor)", "2025-09-18", "The market starts to boom after ~23 Nov 2025", "2025-11-21", "2026-05-22", "up"),
    ("AstroKapoor (Prashant Kapoor)", "2026-08-24", "A big crash in October-November 2026, a 20-40% fall possible", "2026-09-30", "2026-11-30", "fall:20"),
    ("KP astrology (Krish Murali Eswar)", "2026-06", "Nifty falls 30% (worst case 70%), 4 Aug 2026 to 12 Apr 2027", "2026-08-03", "2027-04-12", "fall:30"),
    ("Chariot Palmistry (Sulabh Jain)", "2026-07-23", "Crash at the end of 2026 (recovery Feb 2028)", "2026-07-23", "2027-02-28", "fall:20"),
]


def score_long_calls() -> list[dict]:
    px = S.yahoo_daily("^NSEI", start="2024-01-01")
    out = []
    for who, made, claim, a, b, kind in LONG_CALLS:
        p0 = float(px[:a].iloc[-1])
        w = px[a:b].iloc[1:] if b else px[a:].iloc[1:]
        is_open = b is not None and pd.Timestamp(b) > px.index[-1]
        last, lo, hi = float(w.iloc[-1]), float(w.min()), float(w.max())
        row = {"who": who, "made": made, "claim": claim, "start": f"{a} {p0:,.0f}",
               "end_or_latest": f"{w.index[-1]:%Y-%m-%d} {last:,.0f} ({last / p0 - 1:+.1%})",
               "worst_fall": f"{lo / p0 - 1:+.1%}", "best_rise": f"{hi / p0 - 1:+.1%}", "open": is_open}
        if kind.startswith("fall:"):
            need = int(kind.split(":")[1]) / 100
            hit = lo <= (1 - need) * p0
            row["verdict"] = "right" if hit else ("not yet (window open)" if is_open else f"wrong: worst fall {lo / p0 - 1:+.1%}, needed -{need:.0%}")
        elif kind == "down":
            row["verdict"] = "right" if last < p0 else f"wrong: Nifty {last / p0 - 1:+.1%}"
        else:
            row["verdict"] = "right" if last > p0 else f"wrong: Nifty {last / p0 - 1:+.1%}"
        out.append(row)
    return out


def main() -> None:
    sk = sky_monthly()
    R = rules(sk)
    mk = markets()
    res = {"rules": {}, "holm_6m": {}}
    for name, (on, sign, src) in R.items():
        res["rules"][name] = {"source": src, "claimed": "bearish" if sign < 0 else "bullish"}
        for mname, px in mk.items():
            res["rules"][name][mname] = test_rule(on, px, sign, 0.15 if mname.startswith("S&P") else 0.20)
            res["rules"][name][mname]["episode_test_6m"] = episode_test(on, px, sign)
    for mname in mk:
        ps = {n: v[mname]["p6m"] for n, v in res["rules"].items() if "p6m" in v[mname]}
        res["holm_6m"][mname] = holm(ps)
    res["saturn_rx_metals"] = metals_test(sk)
    res["long_calls"] = score_long_calls()
    now = sk.loc["2026-06-01":"2027-12-01"]
    res["calendar_2026_27"] = {name: [f"{d:%Y-%m}" for d in on.loc["2026-06-01":"2027-12-01"][lambda s: s].index]
                               for name, (on, _, _) in R.items()}
    OUT.write_text(json.dumps(res, indent=1, default=str))
    for name, v in res["rules"].items():
        line = []
        for mname in mk:
            r = v[mname]
            if "p6m" in r:
                line.append(f"{mname[:6]} on{r['n_on_months']:4d} 6m {r['ret6m_on']:+.1f}/{r['ret6m_off']:+.1f} p{r['p6m']:.2f} "
                            f"12m p{r['p12m']:.2f} crash {r['crash6m_on']}/{r['crash6m_off']} p{r['p_crash']:.2f}")
        print(f"{name[:52]:52s} | " + " | ".join(line))
    print("holm", json.dumps(res["holm_6m"])[:600])
    print("metals", json.dumps(res["saturn_rx_metals"])[:900])


if __name__ == "__main__":
    main()
