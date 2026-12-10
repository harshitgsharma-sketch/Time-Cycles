"""Olga Morales's decan claims (Golden Dawn decans, after Muriel Hasbrouck 1940), tested on the S&P 500 and the Nifty.

The zodiac splits into 36 decans of 10° (tropical, from 0° Aries). Each has a planetary ruler in Chaldean order,
starting with Mars at Aries 0–10°: Mars, Sun, Venus, Mercury, Moon, Saturn, Jupiter, repeating.
Mars rules 6 decans, Saturn 5.

Claims tested:
  A. "A very large percentage of trend changes take place on the turn of the 10-day cycle" (the Sun changing decan).
     Turns = swing highs/lows of a 5% (S&P) / 7% (Nifty) zigzag. Statistic: share of turns within ±1 calendar day of
     a Sun decan change, against the share of all trading days that sit there.
  B. "The more planets in decans ruled by Mars, the higher the volatility." Count of the nine bodies Sun–Pluto
     (Moon left out) in Mars decans vs realised volatility over the next 21 trading days.
  C. "When more planets are in decans ruled by Saturn": crashes and lows. Saturn-decan count vs the next 63-day
     return and the next 63-day maximum drawdown.
  For B and C the slow planets sit in a decan for months or years, so both series are demeaned within each
  calendar year (a calm era cannot pass as an effect) and the p-value comes from circularly shifting the count
  series by a random 1–20 years (keeps its autocorrelation), 2,000 times.
  D. Gann's "years ending in 7 are bear years" (her 49-year video: 1929, 1978, 2027), on Shiller's S&P since 1871.

Usage: .venv/bin/python research/decans.py   → research/out/decans.json
"""
import json
import math
from pathlib import Path

import ephem
import numpy as np
import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cycles import sources as S  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "out" / "decans.json"
RNG = np.random.default_rng(7)
BODIES = {"sun": ephem.Sun, "mercury": ephem.Mercury, "venus": ephem.Venus, "mars": ephem.Mars, "jupiter": ephem.Jupiter,
          "saturn": ephem.Saturn, "uranus": ephem.Uranus, "neptune": ephem.Neptune, "pluto": ephem.Pluto}
CHALDEAN = ["mars", "sun", "venus", "mercury", "moon", "saturn", "jupiter"]


def longitudes(start, end):
    rows = []
    for d in pd.date_range(start, end, freq="D"):
        when = ephem.Date((d + pd.Timedelta(hours=18)).to_pydatetime())   # ~1 pm New York
        rows.append({k: math.degrees(ephem.Ecliptic(c(when), epoch=when).lon) % 360 for k, c in BODIES.items()} | {"date": d})
    return pd.DataFrame(rows).set_index("date")


def ruler(lon):
    return np.array(CHALDEAN)[(np.floor(lon / 10).astype(int)) % 7]


def zigzag(px, pct):
    """Indices of alternating swing highs/lows that reverse by at least pct."""
    turns, trend, ext_i, ext = [], 0, 0, px.iloc[0]
    for i, p in enumerate(px.values):
        if trend >= 0:
            if p > ext or trend == 0 and p > ext:
                ext, ext_i = p, i
            if p < ext * (1 - pct):
                turns.append(ext_i); trend, ext, ext_i = -1, p, i
                continue
        if trend <= 0:
            if p < ext:
                ext, ext_i = p, i
            if p > ext * (1 + pct):
                turns.append(ext_i); trend, ext, ext_i = 1, p, i
    return px.index[turns]


def shift_p(x, y, years_min=1, years_max=20, n=2000):
    """Correlation of year-demeaned x and y; p from circular shifts of x (two-sided)."""
    obs = np.corrcoef(x, y)[0, 1]
    m = len(x)
    lo, hi = 252 * years_min, min(252 * years_max, m - 252)
    sims = np.array([np.corrcoef(np.roll(x, RNG.integers(lo, hi)), y)[0, 1] for _ in range(n)])
    return float(obs), float((np.abs(sims) >= abs(obs)).mean())


def demean_year(s):
    return s - s.groupby(s.index.year).transform("mean")


def run_market(name, px, lon_all, pct):
    px = px.dropna()
    lon = lon_all
    lon = lon.reindex(px.index, method="ffill")
    r = np.log(px).diff()
    out = {"market": name, "start": str(px.index[0].date()), "end": str(px.index[-1].date()), "days": len(px)}

    # A. Sun decan turns
    allsun = lon_all["sun"].loc[px.index[0]:px.index[-1]]
    dec = np.floor(allsun / 10)
    change_days = allsun.index[1:][dec.values[1:] != dec.values[:-1]]
    near = pd.Series(False, index=px.index)
    for d in change_days:
        near |= (px.index >= d - pd.Timedelta(days=1)) & (px.index <= d + pd.Timedelta(days=1))
    turns = zigzag(px, pct)
    k, nT, base = int(near.loc[turns].sum()), len(turns), float(near.mean())
    from scipy.stats import binomtest
    out["A_sun_decan_turns"] = {"zigzag_pct": pct, "turns": nT, "near_change": k, "share": round(k / nT, 3),
                                "base_share": round(base, 3), "p_one_sided": round(binomtest(k, nT, base, "greater").pvalue, 3)}

    # B, C. counts
    rul = pd.DataFrame({b: ruler(lon[b].values) for b in BODIES}, index=lon.index)
    mars_n = (rul == "mars").sum(axis=1)
    sat_n = (rul == "saturn").sum(axis=1)
    fvol = r[::-1].rolling(21).std()[::-1].shift(-1) * np.sqrt(252)
    fret = (np.log(px).shift(-63) - np.log(px))
    fdd = pd.Series([(px.iloc[i:i + 64].min() / px.iloc[i] - 1) if i + 63 < len(px) else np.nan for i in range(len(px))], index=px.index)
    ok = fvol.notna() & fret.notna() & fdd.notna()
    md, vd = demean_year(mars_n[ok].astype(float)), demean_year(fvol[ok])
    sd, rd, dd = demean_year(sat_n[ok].astype(float)), demean_year(fret[ok]), demean_year(fdd[ok])
    cB, pB = shift_p(md.values, vd.values)
    cC1, pC1 = shift_p(sd.values, rd.values)
    cC2, pC2 = shift_p(sd.values, dd.values)
    hi_m, lo_m = mars_n[ok] >= 4, mars_n[ok] <= 1
    hi_s, lo_s = sat_n[ok] >= 4, sat_n[ok] <= 1
    out["B_mars_decans_vol"] = {"corr_year_demeaned": round(cB, 3), "p": round(pB, 3),
                                "fwd_vol_4plus": round(float(fvol[ok][hi_m].mean()), 3), "days_4plus": int(hi_m.sum()),
                                "fwd_vol_0to1": round(float(fvol[ok][lo_m].mean()), 3), "fwd_vol_all": round(float(fvol[ok].mean()), 3)}
    out["C_saturn_decans"] = {"corr_ret63": round(cC1, 3), "p_ret63": round(pC1, 3), "corr_dd63": round(cC2, 3), "p_dd63": round(pC2, 3),
                              "ret63_4plus": round(float(fret[ok][hi_s].mean()), 4), "days_4plus": int(hi_s.sum()),
                              "ret63_0to1": round(float(fret[ok][lo_s].mean()), 4), "ret63_all": round(float(fret[ok].mean()), 4)}
    # Sun alone (pure calendar): mean |daily return| by the Sun's decan ruler
    sunrul = rul["sun"]
    absr = r.abs()
    out["sun_ruler_abs_ret_bp"] = {k: round(float(absr[sunrul == k].mean() * 1e4), 1) for k in CHALDEAN}
    return out, mars_n, sat_n


def years_ending_7():
    sh = S.shiller_monthly()
    col = [c for c in sh.columns if c.lower().startswith(("p", "sp", "price"))][0]
    tr = sh[col].resample("YS").last()
    yr = tr.pct_change().dropna()
    yr.index = yr.index.year
    yr = yr[yr.index >= 1872]
    seven = yr[yr.index % 10 == 7]
    rest = yr[yr.index % 10 != 7]
    sims = np.array([yr.sample(len(seven), random_state=i).mean() for i in range(5000)])
    return {"series": f"Shiller {col}, calendar-year price change", "years": int(len(yr)),
            "ending_7_mean": round(float(seven.mean()), 4), "others_mean": round(float(rest.mean()), 4),
            "ending_7_down": int((seven < 0).sum()), "ending_7_n": int(len(seven)),
            "others_down_share": round(float((rest < 0).mean()), 3),
            "p_lower": round(float((sims <= seven.mean()).mean()), 3),
            "detail": {int(k): round(float(v), 3) for k, v in seven.items()}}


def main():
    res = {}
    spx = S.yahoo_daily("^GSPC", start="1950-01-01")
    lon_us = longitudes("1950-01-01", str(spx.index[-1].date()))
    res["sp500"], mars_us, sat_us = run_market("S&P 500", spx, lon_us, 0.05)
    nf = S.yahoo_daily("^NSEI", start="2007-01-01")
    res["nifty"], _, _ = run_market("Nifty 50", nf, lon_us, 0.07)
    res["D_years_ending_7"] = years_ending_7()
    # her dated calls
    p = spx
    win = p.loc["2026-02-13":"2026-03-06"]
    res["call_nyse_feb2026"] = {"claim": "NYSE chart triggered 17-28 Feb 2026: shock, volatility",
                                "close_16feb": round(float(p.loc[:"2026-02-16"].iloc[-1]), 1),
                                "close_27feb": round(float(p.loc[:"2026-02-27"].iloc[-1]), 1),
                                "max_dd_17feb_6mar": round(float(win.loc["2026-02-17":].min() / p.loc[:"2026-02-16"].iloc[-1] - 1), 4),
                                "vol_17_28feb": round(float(np.log(p).diff().loc["2026-02-17":"2026-02-28"].std() * np.sqrt(252)), 3),
                                "vol_2026_median_21d": round(float(np.log(p).diff().loc["2026"].rolling(10).std().median() * np.sqrt(252)), 3)}
    nov = np.log(p).diff().loc["2026-11-01":"2026-11-30"]
    res["call_mars_decans_nov2026"] = {"claim": "Mars-decan build-up: November 2026 volatile",
                                       "nov_vol": round(float(nov.std() * np.sqrt(252)), 3),
                                       "nov_return": round(float(p.loc[:"2026-11-30"].iloc[-1] / p.loc[:"2026-10-31"].iloc[-1] - 1), 4),
                                       "vol_2026_median_monthly": round(float(np.log(p).diff().loc["2026"].groupby(pd.Grouper(freq="MS")).std().median() * np.sqrt(252)), 3),
                                       "mars_count_nov2026_max": int(mars_us.loc["2026-11"].max())}
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
