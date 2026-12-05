"""The remaining "wild" directions (research/WILD_IDEAS.md). Each is a short, honest test; most are one-off checks.

  4. Credit and liquidity: India's credit-to-GDP gap and credit growth (BIS), the dollar cycle (DXY, USD/INR),
     US 10-year yield and Fed rate phases (BIS policy rates) -> Sensex over the next 12 and 36 months.
  7. Global lead-lag: does the S&P 500 (or Hang Seng, crude, the dollar) lead the Nifty? Daily (overnight information)
     and monthly (past 1-6 months -> next month). And the reverse, as a check.
  5. Hindu-calendar behaviour: Pitru Paksha (16 days when many avoid buying anything new) vs Navratri-to-Diwali (festive
     buying), for the Nifty, Nifty Auto and gold in rupees. Dates from the ephemeris (new moons) and Diwali.
  9. Cricket and national mood: India's knockout/final losses and wins in ICC tournaments -> next trading day.
  8. Space weather: geomagnetic storms (GFZ Potsdam Ap index, 1932-) -> next 6 trading days (Krivelyova & Robotti 2003),
     on the S&P 500 (1950-), Sensex (1997-) and Nifty (2007-).
 10. Machine-found cycles: the strongest 3 cycles found in the first half of the data, frozen and projected into the
     second half (S&P 500 1950-1987 -> 1988-2026; Sensex 1997-2011 -> 2012-2026). And the "Nifty birth chart":
     slow-planet transits to the Sun and Moon of 3 Nov 1995 (the Nifty's base date).
Nulls: rotations of the signal against the market (state/lag tests), same-year random windows (calendar windows),
random-phase cycles (machine cycles). p-values one-sided in the claimed direction unless stated.

    .venv/bin/python research/wild_ideas.py      -> research/out/wild_ideas.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import ephem
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from cycles import sources as S  # noqa: E402
from cycles.stats import holm  # noqa: E402
import nifty_deep as ND  # noqa: E402
import astro_long as AL  # noqa: E402

RNG = np.random.default_rng(10)
OUT = ROOT / "research" / "out" / "wild_ideas.json"
DATA = ROOT / "data"


def monthly(sym, start="1990-01-01"):
    return S.yahoo_daily(sym, start=start).dropna().resample("MS").last()


def rot_corr(x: pd.Series, y: pd.Series, side: int, min_shift=36, n=4000) -> dict:
    d = pd.concat([x, y], axis=1, join="inner").dropna()
    a, b = d.iloc[:, 0].values, d.iloc[:, 1].values
    real = spearmanr(a, b).statistic
    ks = RNG.integers(min_shift, len(a) - min_shift, n)
    null = np.array([spearmanr(np.roll(a, k), b).statistic for k in ks])
    p = float((np.sum(null <= real) + 1) / (n + 1)) if side < 0 else (float((np.sum(null >= real) + 1) / (n + 1)) if side > 0 else
                                                                      float((np.sum(np.abs(null) >= abs(real)) + 1) / (n + 1)))
    h = len(a) // 2
    return {"n": int(len(a)), "rank_corr": round(float(real), 3), "p": round(p, 4),
            "halves": [round(float(spearmanr(a[:h], b[:h]).statistic), 3), round(float(spearmanr(a[h:], b[h:]).statistic), 3)]}


# ------------------------------------------------------------------ 4. credit and liquidity

def credit_liquidity() -> dict:
    sx = monthly("^BSESN", "1997-01-01")
    lp = np.log(sx)
    f12, f36 = lp.shift(-12) - lp, lp.shift(-36) - lp
    out = {}
    gap = S.bis("WS_CREDIT_GAP", "1.0", "Q..P.A.C", "bis_gap_all.csv")
    g = gap[gap["BORROWERS_CTY"] == "IN"].set_index("date")["value"].dropna().sort_index()
    g = g.resample("MS").ffill().shift(4)                     # BIS publishes with about a 1-quarter lag; use only what was known
    tc = S.bis("WS_TC", "2.0", "Q.US+IN+JP+CN+GB.P.A.M.770.A", "bis_tc.csv")
    cr = tc[tc["BORROWERS_CTY"] == "IN"].set_index("date")["value"].dropna().sort_index()
    crg = (cr - cr.shift(4)).resample("MS").ffill().shift(4)  # change in credit-to-GDP over a year (pts), known with a lag
    dxy = monthly("DX-Y.NYB")
    inr = monthly("INR=X", "2003-01-01")
    tnx = monthly("^TNX")
    tests = {
        "India credit-to-GDP gap -> Sensex next 12m (claim: high gap, lower returns)": (g, f12, -1, 36),
        "India credit-to-GDP gap -> Sensex next 36m": (g, f36, -1, 36),
        "India credit growth (1y change in credit/GDP) -> next 12m": (crg, f12, -1, 36),
        "Dollar index 12m change -> Sensex next 12m (claim: strong dollar hurts EM)": (np.log(dxy) - np.log(dxy).shift(12), f12, -1, 36),
        "USD/INR 12m change -> Sensex next 12m (claim: weak rupee, lower returns)": (np.log(inr) - np.log(inr).shift(12), f12, -1, 36),
        "US 10-year yield 12m change -> Sensex next 12m (claim: rising yields hurt)": (tnx - tnx.shift(12), f12, -1, 36),
    }
    for k, (x, y, side, ms) in tests.items():
        out[k] = rot_corr(x, y, side, ms)
    pol = S.bis("WS_CBPOL", "1.0", "M.US+IN", "bis_cbpol.csv")
    us = pol[pol["REF_AREA"] == "US"].set_index("date")["value"].dropna().sort_index().resample("MS").last() if "REF_AREA" in pol else None
    if us is not None:
        easing = (us.diff(6) < 0).astype(float)
        out["Fed easing phase (rate lower than 6 months ago) -> Sensex next 12m (claim: easing helps)"] = rot_corr(easing, f12, +1, 36)
    ps = [v["p"] for v in out.values()]
    for (k, v), a in zip(out.items(), holm(ps)):
        v["p_holm"] = round(float(a), 3)
    return out


# ------------------------------------------------------------------ 7. lead-lag

def lead_lag() -> dict:
    out = {}
    nf = S.yahoo_daily("^NSEI", start="2007-01-01").dropna()
    for nm, sym in (("S&P 500", "^GSPC"), ("Hang Seng", "^HSI"), ("Crude oil", "CL=F"), ("Dollar index", "DX-Y.NYB")):
        x = S.yahoo_daily(sym, start="2007-01-01").dropna()
        rx = np.log(x).diff()
        rn = np.log(nf).diff()
        # US day t closes after India's day t; India's day t+1 is the first chance to react.
        d = pd.concat([rx.rename("x"), rn.shift(-1).rename("n_next"), rn.rename("n_same")], axis=1).dropna()
        out[f"daily: {nm} today -> Nifty next day"] = {"corr": round(float(d["x"].corr(d["n_next"])), 3), "days": int(len(d))}
        mx, mn = np.log(x.resample("MS").last()), np.log(nf.resample("MS").last())
        for L in (1, 3, 6):
            past = mx - mx.shift(L)
            nxt = mn.shift(-1) - mn
            out[f"monthly: {nm} past {L}m -> Nifty next month"] = rot_corr(past, nxt, 0, 24)
    sp = np.log(S.yahoo_daily("^GSPC", start="2007-01-01").dropna().resample("MS").last())
    mn = np.log(nf.resample("MS").last())
    for L in (1, 3, 6):
        out[f"reverse: Nifty past {L}m -> S&P 500 next month"] = rot_corr(mn - mn.shift(L), sp.shift(-1) - sp, 0, 24)
    mon = {k: v for k, v in out.items() if "p" in v}
    for (k, v), a in zip(mon.items(), holm([v["p"] for v in mon.values()])):
        v["p_holm"] = round(float(a), 3)
    return out


# ------------------------------------------------------------------ 5. Hindu calendar windows

def hindu_windows() -> dict:
    eph, ev = ND.load_eph()
    diwali = [pd.Timestamp(d) for d in ND.diwali_dates(ev)]
    nm = ev[ev["event"] == "New moon"]["date"].sort_values().reset_index(drop=True)
    fm = ev[ev["event"] == "Full moon"]["date"].sort_values().reset_index(drop=True)
    win = {"Pitru Paksha (full moon -> Mahalaya new moon)": [], "Navratri to Dhanteras (Mahalaya new moon -> 2 days before Diwali)": []}
    for d in diwali:
        prev = nm[nm < d - pd.Timedelta(days=20)]
        if not len(prev):
            continue
        mahalaya = prev.iloc[-1]
        fprev = fm[fm < mahalaya]
        if not len(fprev):
            continue
        win["Pitru Paksha (full moon -> Mahalaya new moon)"].append((fprev.iloc[-1], mahalaya))
        win["Navratri to Dhanteras (Mahalaya new moon -> 2 days before Diwali)"].append((mahalaya + pd.Timedelta(days=1), d - pd.Timedelta(days=2)))
    gold = (S.yahoo_daily("GC=F", start="2003-12-01") * S.yahoo_daily("INR=X", start="2003-12-01")).dropna()
    assets = {"Nifty": S.yahoo_daily("^NSEI", start="2007-01-01"), "Sensex": S.yahoo_daily("^BSESN", start="1997-01-01"),
              "Nifty Auto": S.yahoo_daily("^CNXAUTO", start="2011-01-01"), "Gold in rupees": gold}
    claim = {"Pitru Paksha (full moon -> Mahalaya new moon)": -1, "Navratri to Dhanteras (Mahalaya new moon -> 2 days before Diwali)": +1}
    out = {"dates": {k: [f"{a:%Y-%m-%d}..{b:%Y-%m-%d}" for a, b in v][-5:] for k, v in win.items()}}
    for an, px in assets.items():
        px = px.dropna()
        r = np.log(px).diff().dropna()
        days = r.index
        for wn, ws in win.items():
            ws = [(a, b) for a, b in ws if a >= days[0] and b <= days[-1]]
            if len(ws) < 5:
                continue
            idx = [(days.searchsorted(a), days.searchsorted(b, side="right") - 1) for a, b in ws]
            def stat(ix):
                m = np.zeros(len(r), bool)
                for a, b in ix:
                    m[a:b + 1] = True
                return float(r.values[m].mean())
            real = stat(idx)
            years = days.year.values
            null = []
            for _ in range(3000):
                ix = []
                for a, b in idx:
                    yy = np.where(years == years[a])[0]
                    L = b - a
                    s = int(RNG.integers(yy[0], max(yy[0] + 1, yy[-1] - L + 1)))
                    ix.append((s, s + L))
                null.append(stat(ix))
            null = np.array(null)
            side = claim[wn]
            p = float((np.sum(null <= real) + 1) / 3001) if side < 0 else float((np.sum(null >= real) + 1) / 3001)
            per = [float(np.log(px[:days[b]].iloc[-1] / px[:days[a]].iloc[-1])) for a, b in idx]
            out[f"{an}: {wn}"] = {"years": len(idx), "excess_bp_per_day": round((real - float(null.mean())) * 1e4, 1), "p": round(p, 4),
                                  "share_of_years_up": round(float(np.mean(np.array(per) > 0)), 2),
                                  "avg_window_return_pct": round(float(np.expm1(np.mean(per))) * 100, 2)}
    tests = {k: v for k, v in out.items() if isinstance(v, dict) and "p" in v}
    for (k, v), a in zip(tests.items(), holm([v["p"] for v in tests.values()])):
        v["p_holm"] = round(float(a), 3)
    return out


# ------------------------------------------------------------------ 9. cricket

# India in ICC knockouts/finals (ODI World Cup, T20 World Cup, Champions Trophy, World Test Championship final), plus the
# two shock group-stage exits. Day of result (IST); a night finish is treated as that calendar day.
CRICKET = [
    ("2003-03-23", "loss", "ODI World Cup final v Australia"), ("2007-03-23", "loss", "ODI World Cup exit v Sri Lanka"),
    ("2007-09-24", "win", "T20 World Cup final v Pakistan"), ("2011-04-02", "win", "ODI World Cup final v Sri Lanka"),
    ("2013-06-23", "win", "Champions Trophy final v England"), ("2014-04-06", "loss", "T20 World Cup final v Sri Lanka"),
    ("2015-03-26", "loss", "ODI World Cup semi v Australia"), ("2016-03-31", "loss", "T20 World Cup semi v West Indies"),
    ("2017-06-18", "loss", "Champions Trophy final v Pakistan"), ("2019-07-10", "loss", "ODI World Cup semi v New Zealand"),
    ("2021-06-23", "loss", "WTC final v New Zealand"), ("2021-10-31", "loss", "T20 World Cup exit v New Zealand"),
    ("2022-11-10", "loss", "T20 World Cup semi v England"), ("2023-06-11", "loss", "WTC final v Australia"),
    ("2023-11-19", "loss", "ODI World Cup final v Australia"), ("2024-06-29", "win", "T20 World Cup final v South Africa"),
    ("2025-03-09", "win", "Champions Trophy final v New Zealand"),
]


def cricket() -> dict:
    out = {}
    for nm, sym, st in (("Sensex", "^BSESN", "1997-01-01"), ("Nifty", "^NSEI", "2007-01-01")):
        px = S.yahoo_daily(sym, start=st).dropna()
        r = np.log(px).diff().dropna()
        sd = float(r.std())
        rows = []
        for d, res, what in CRICKET:
            d = pd.Timestamp(d)
            if d < r.index[0]:
                continue
            i = r.index.searchsorted(d + pd.Timedelta(days=1))
            if i >= len(r):
                continue
            rows.append({"date": f"{d:%Y-%m-%d}", "result": res, "match": what, "next_day": f"{r.index[i]:%Y-%m-%d}",
                         "next_day_ret_pct": round(float(r.iloc[i]) * 100, 2), "in_sd": round(float(r.iloc[i]) / sd, 2)})
        df = pd.DataFrame(rows)
        loss = df[df["result"] == "loss"]["next_day_ret_pct"].values
        win = df[df["result"] == "win"]["next_day_ret_pct"].values
        # null: random trading days (same count), 20,000 draws
        null = np.array([r.values[RNG.integers(0, len(r), len(loss))].mean() * 100 for _ in range(20000)])
        out[nm] = {"losses": int(len(loss)), "avg_next_day_after_loss_pct": round(float(loss.mean()), 3),
                   "share_down_after_loss": round(float(np.mean(loss < 0)), 2), "all_days_avg_pct": round(float(r.mean() * 100), 3),
                   "p_loss_lower": round(float((np.sum(null <= loss.mean()) + 1) / 20001), 3),
                   "wins": int(len(win)), "avg_next_day_after_win_pct": round(float(win.mean()), 3) if len(win) else None,
                   "events": rows}
    return out


# ------------------------------------------------------------------ 8. space weather

def geomagnetic() -> dict:
    raw = S._get("https://kp.gfz-potsdam.de/app/files/Kp_ap_Ap_SN_F107_since_1932.txt", "gfz_kp_ap.txt", 7 * 86400).decode()
    rows = []
    for line in raw.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        p = line.split()
        if len(p) < 24:
            continue
        rows.append((pd.Timestamp(int(p[0]), int(p[1]), int(p[2])), float(p[23])))
    ap = pd.Series(dict(rows))
    ap = ap[ap >= 0]
    out = {"ap_days": [f"{ap.index[0]:%Y-%m-%d}", f"{ap.index[-1]:%Y-%m-%d}"]}
    storm_days = ap[ap >= 30]                                     # "storm" day (Ap >= 30, roughly Kp 5)
    onsets = storm_days.index[~storm_days.index.to_series().diff().dt.days.fillna(99).le(3).values]
    out["storm_onsets"] = int(len(onsets))
    for nm, sym, st in (("S&P 500", "^GSPC", "1950-01-01"), ("Sensex", "^BSESN", "1997-01-01"), ("Nifty", "^NSEI", "2007-01-01")):
        px = S.yahoo_daily(sym, start=st).dropna()
        r = np.log(px).diff().dropna()
        m = np.zeros(len(r), bool)
        for d in onsets:
            i = r.index.searchsorted(d)
            m[i:i + 6] = True
        x = r.values
        real = x[m].mean() - x[~m].mean()
        ks = RNG.integers(250, len(x) - 250, 3000)
        null = np.array([x[np.roll(m, k)].mean() - x[~np.roll(m, k)].mean() for k in ks])
        half = len(x) // 2
        h = [round(float((x[:half][m[:half]].mean() - x[:half][~m[:half]].mean()) * 25200), 1),
             round(float((x[half:][m[half:]].mean() - x[half:][~m[half:]].mean()) * 25200), 1)]
        out[nm] = {"share_of_days_in_window": round(float(m.mean()), 3), "excess_pct_per_year": round(float(real) * 25200, 1),
                   "p_lower": round(float((np.sum(null <= real) + 1) / 3001), 3), "halves_pct_per_year": h}
    return out


# ------------------------------------------------------------------ 10. machine-found cycles and the Nifty birth chart

def frozen_cycles(px: pd.Series, split: str, k=3) -> dict:
    w = np.log(px.resample("W-FRI").last().dropna())
    tr, te = w[w.index < split], w[w.index >= split]
    t_tr = np.arange(len(tr))
    coef = np.polyfit(t_tr, tr.values, 1)
    resid = tr.values - np.polyval(coef, t_tr)
    freqs = np.fft.rfftfreq(len(resid))
    spec = np.abs(np.fft.rfft(resid)) ** 2
    ok = (freqs > 0) & (1 / np.where(freqs > 0, freqs, 1) >= 20) & (1 / np.where(freqs > 0, freqs, 1) <= len(resid) / 2)
    top = np.argsort(np.where(ok, spec, 0))[-k:]
    def fit_predict(fr, phase_shift=None):
        X = np.column_stack([np.ones(len(t_tr))] + [f(2 * np.pi * fr_ * t_tr) for fr_ in fr for f in (np.sin, np.cos)])
        b = np.linalg.lstsq(X, resid, rcond=None)[0]
        t_te = np.arange(len(tr), len(tr) + len(te))
        Xt = np.column_stack([np.ones(len(t_te))] + [f(2 * np.pi * fr_ * t_te + (phase_shift or 0)) for fr_ in fr for f in (np.sin, np.cos)])
        return Xt @ b
    pred = fit_predict(freqs[top])
    h = 13
    dp = pred[h:] - pred[:-h]                                   # cycle's forecast 13-week change
    da = te.values[h:] - te.values[:-h]                         # actual 13-week change
    hit = float(np.mean(np.sign(dp) == np.sign(da)))
    always_up = float(np.mean(da > 0))
    real = spearmanr(dp, da).statistic
    null = []
    for _ in range(1000):
        p2 = fit_predict(freqs[top], phase_shift=RNG.uniform(0, 2 * np.pi))
        d2 = p2[h:] - p2[:-h]
        null.append(spearmanr(d2, da).statistic)
    null = np.array(null)
    return {"train": f"{tr.index[0]:%Y}-{tr.index[-1]:%Y}", "test": f"{te.index[0]:%Y}-{te.index[-1]:%Y}",
            "cycles_weeks": [round(float(1 / freqs[i]), 1) for i in top], "test_rank_corr_13w": round(float(real), 3),
            "p_vs_random_phase": round(float((np.sum(null >= real) + 1) / 1001), 3),
            "direction_hit_rate": round(hit, 3), "always_up_rate": round(always_up, 3)}


def nifty_birth_chart() -> dict:
    t = ephem.Date("1995/11/3 04:30")                            # Nifty base date, 10:00 IST
    natal = {"sun": math.degrees(ephem.Ecliptic(ephem.Sun(t), epoch=t).lon) % 360,
             "moon": math.degrees(ephem.Ecliptic(ephem.Moon(t), epoch=t).lon) % 360}
    sk = AL.sky_monthly("1996-01-01", "2028-12-01")
    def hard(p, pt, orb=5):
        s = np.abs((sk[p] - pt + 180) % 360 - 180)
        return (s < orb) | (np.abs(s - 90) < orb) | (s > 180 - orb)
    def soft(p, pt, orb=5):
        s = np.abs((sk[p] - pt + 180) % 360 - 180)
        return (s < orb) | (np.abs(s - 120) < orb)
    rules = {"Saturn hard aspect to natal Sun or Moon (bearish)": (hard("saturn", natal["sun"]) | hard("saturn", natal["moon"]), -1),
             "Jupiter conjunct/trine natal Sun or Moon (bullish)": (soft("jupiter", natal["sun"]) | soft("jupiter", natal["moon"]), +1),
             "Uranus/Neptune/Pluto hard aspect to natal Sun or Moon (bearish)": (
                 hard("uranus", natal["sun"]) | hard("uranus", natal["moon"]) | hard("neptune", natal["sun"]) |
                 hard("neptune", natal["moon"]) | hard("pluto", natal["sun"]) | hard("pluto", natal["moon"]), -1)}
    out = {"natal_tropical_deg": {k: round(v, 1) for k, v in natal.items()}}
    for mk, sym, st in (("Nifty", "^NSEI", "2007-01-01"), ("Sensex", "^BSESN", "1997-01-01")):
        m = S.yahoo_daily(sym, start=st).dropna().resample("MS").last()
        for rn, (on, sign) in rules.items():
            r = AL.test_rule(pd.Series(on.values, index=sk.index), m, sign, 0.20)
            e = AL.episode_test(pd.Series(on.values, index=sk.index), m, sign)
            out[f"{mk}: {rn}"] = {"months_on": r.get("n_on_months"), "ret6m_on_off": [r.get("ret6m_on"), r.get("ret6m_off")],
                                  "p6m": r.get("p6m"), "episodes": e}
        out[f"{mk}: active Dec 2026 - Dec 2027"] = {rn: [f"{d:%Y-%m}" for d in sk.index[on.values] if pd.Timestamp("2026-12-01") <= d <= pd.Timestamp("2027-12-01")]
                                                     for rn, (on, _) in rules.items()}
    return out


def main() -> None:
    res = {}
    for k, f in (("4_credit_liquidity", credit_liquidity), ("7_lead_lag", lead_lag), ("5_hindu_calendar", hindu_windows),
                 ("9_cricket", cricket), ("8_geomagnetic", geomagnetic)):
        print("…", k, flush=True)
        res[k] = f()
    print("… 10_machine_cycles", flush=True)
    res["10_machine_cycles"] = {"S&P 500": frozen_cycles(S.yahoo_daily("^GSPC", start="1950-01-01").dropna(), "1988-01-01"),
                                "Sensex": frozen_cycles(S.yahoo_daily("^BSESN", start="1997-01-01").dropna(), "2012-01-01"),
                                "Nifty birth chart": nifty_birth_chart()}
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str)[:15000])


if __name__ == "__main__":
    main()
