"""Area 10 · Natural and astronomical cycles: sunspots, ENSO, AMO, the Moon."""
import numpy as np
import pandas as pd
from scipy.signal import find_peaks

from cycles import page as P
from cycles import sources as S
from cycles.stats import band_strength, group_test, permutation_gap, spectral_test

SYNODIC = 29.530588853
NEW_MOON_REF = pd.Timestamp("2000-01-06 18:14")


def build():
    ss = S.sunspots_monthly()
    annual = ss.groupby(ss.index.year).mean()
    annual = annual[annual.index < pd.Timestamp.now().year]
    res = spectral_test(annual.values, "ar1", n_sur=1500, min_period=3, seed=101)
    solar = band_strength(res, 9, 13)

    smooth = ss.rolling(13, center=True).mean().dropna()
    mins, _ = find_peaks(-smooth.values, distance=7 * 12)
    min_dates = smooth.index[mins]
    lengths = np.diff(min_dates.year + min_dates.month / 12)

    # S&P real returns by years since the last solar minimum (Shiller monthly, 1871–2023).
    sh = S.shiller_monthly()
    ret = sh["real_tr"].pct_change().mul(1200).dropna()  # annualised monthly real return, %
    last_min = pd.Series(min_dates, index=min_dates).reindex(ret.index, method="ffill")
    ok = last_min.notna().values
    ret = ret[ok]
    yrs = np.clip(((ret.index - pd.DatetimeIndex(last_min.values[ok])).days / 365.25).astype(int), 0, 10)
    by_phase = pd.DataFrame({"r": ret.values, "y": yrs}).groupby("y")["r"]
    p_solar = group_test(ret.values, np.asarray(yrs), n=3000)

    # Lunar: S&P 500 daily returns by Moon phase.
    spx = S.yahoo_daily("^GSPC", start="1950-01-01")
    r = np.log(spx).diff().dropna() * 100
    age = ((r.index - NEW_MOON_REF).total_seconds() / 86400) % SYNODIC
    bucket = (np.floor(age / SYNODIC * 8) % 8).astype(int)
    names = ["New", "Waxing crescent", "First quarter", "Waxing gibbous", "Full", "Waning gibbous", "Last quarter", "Waning crescent"]
    lunar = pd.DataFrame({"r": r.values, "b": bucket}).groupby("b")["r"]
    near_new = np.where((age < 3.5) | (age > SYNODIC - 3.5), "new", np.where(np.abs(age - SYNODIC / 2) < 3.5, "full", "other"))
    gap, p_moon = permutation_gap(r.values, near_new, "new", "full", n=3000)

    oni = S.noaa_table("https://psl.noaa.gov/data/correlation/oni.data", "noaa_oni.txt")
    r_oni = spectral_test(oni.values, "ar1", n_sur=800, min_period=6, seed=103)
    enso = band_strength(r_oni, 2 * 12, 7 * 12)
    amo = S.noaa_table("https://psl.noaa.gov/data/correlation/amon.us.long.data", "noaa_amo.txt")
    amo_s = amo.rolling(121, center=True).mean().dropna()

    panels = [
        P.chart("Sunspots since 1749", f"Monthly sunspot number (SILSO) with the 13-month smoothed line. {len(min_dates)} solar minima found; cycle length "
                f"{lengths.mean():.1f} ± {lengths.std():.1f} years.",
                [P.series_line(ss, "Monthly", "--accent-2@0.35", width=0.8), P.series_line(smooth, "13-month smoothed", "--accent-2", width=1.6),
                 P.points(P.xs(min_dates), [0] * len(min_dates), "Solar minima", "--ink", size=6)],
                {"yaxis": {"title": {"text": "sunspot number"}}}, wide=True),
        P.spectrum_panel(res, "The benchmark: a cycle that is real", f"Annual sunspots vs red noise. The ~11-year solar cycle scores {solar:.2f} against a strict bar of "
                         f"{res['family']:.2f}. This is what a genuine cycle looks like on these charts.",
                         scale=1, unit="years", bands=[(9, 13, "Solar cycle")]),
        P.chart("Do stocks follow the solar cycle?", f"Average real S&P return (annualised) by years since the last solar minimum, 1871–2023. Permutation p = {p_solar:.2f}"
                f"{' — a real difference' if p_solar < 0.05 else ' — no reliable link'}.",
                [P.bars([str(k) + ("+" if k == 10 else "") for k in by_phase.mean().index], P.ys(by_phase.mean().values, 1), "Avg real return %/yr", "--accent-2",
                        err=P.ys(by_phase.sem().values, 1))],
                {"xaxis": {"title": {"text": "years since solar minimum"}}, "yaxis": {"title": {"text": "% per year"}}, "showlegend": False}),
        P.chart("Do stocks follow the Moon?", f"Average S&P 500 daily return by Moon phase since 1950. Days within 3.5 days of new moon minus full moon: {gap * 252:+.1f}% a year, "
                f"p = {p_moon:.2f}{' — a real difference' if p_moon < 0.05 else ' — could be chance'}.",
                [P.bars(names, P.ys(lunar.mean().values * 252, 1), "Annualised return %", ["--ink" if i in (0, 4) else "--muted" for i in range(8)],
                        err=P.ys(lunar.sem().values * 252, 1))],
                {"yaxis": {"title": {"text": "% per year"}}, "showlegend": False}),
        P.chart("El Niño / La Niña (ONI)", f"Ocean temperature anomaly in the Pacific since 1950. The 2–7 year ENSO band scores {enso:.2f} vs strict bar {r_oni['family']:.2f}. "
                "It is irregular, not clockwork, and matters most for crops and commodity prices.",
                [P.series_line(oni.clip(lower=0), "El Niño", "--bad", fill="tozeroy", width=0.8),
                 P.series_line(oni.clip(upper=0), "La Niña", "--accent", fill="tozeroy", width=0.8)],
                {"yaxis": {"title": {"text": "°C anomaly"}}}),
        P.chart("Atlantic Multidecadal Oscillation", "North Atlantic temperature anomaly since 1856, with a 10-year average. Warm and cool phases last decades "
                "(often quoted as a 60–70 year cycle), but 167 years hold only about 2.5 of them: descriptive.",
                [P.series_line(amo, "Monthly", "--muted@0.4", width=0.6), P.series_line(amo_s, "10-year average", "--c4", width=2)],
                {"yaxis": {"title": {"text": "°C anomaly"}}}),
    ]
    status = "supported" if solar > res["family"] else "mixed"
    enso_txt = ("clears the strict bar" if enso > r_oni["family"] else "beats the loose band only" if enso > 1 else "does not beat red noise")
    links = "don't hold" if min(p_solar, p_moon) >= 0.05 else "are mixed"
    head = (f"The ~11-year solar cycle {'is the clearest cycle in this whole project' if solar > res['family'] else 'is weaker than expected'} "
            f"(strength <b>{solar:.1f}</b> vs strict bar {res['family']:.1f}); ENSO's 2–7 year band {enso_txt} ({enso:.2f}). "
            f"The links to markets {links}: solar phase vs stock returns p = {p_solar:.2f}, Moon phase p = {p_moon:.2f}.")
    return {"id": "a10", "num": 10, "title": "Natural and astronomical cycles", "question": "Do solar, lunar and climate cycles exist, and do they move markets?",
            "status": status, "headline": head,
            "sources": "SILSO sunspot numbers (Royal Observatory of Belgium); NOAA PSL ONI and AMO indices; Shiller S&P real returns; S&P 500 daily via Yahoo Finance.",
            "panels": panels}
