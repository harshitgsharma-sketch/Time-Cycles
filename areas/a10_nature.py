"""Area 10 · Natural and astronomical cycles: sunspots, ENSO, AMO, the Moon."""
import numpy as np
import pandas as pd
from scipy.signal import find_peaks

from cycles import page as P
from cycles import sources as S
from cycles.reference import NBER
from cycles.stats import band_strength, group_test, holm, permutation_gap, spectral_test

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

    # Moon on the Nifty too (cross-market check).
    nf = S.yahoo_daily("^NSEI", start="2007-09-01")
    rn = np.log(nf).diff().dropna() * 100
    age_n = ((rn.index - NEW_MOON_REF).total_seconds() / 86400) % SYNODIC
    near_n = np.where((age_n < 3.5) | (age_n > SYNODIC - 3.5), "new", np.where(np.abs(age_n - SYNODIC / 2) < 3.5, "full", "other"))
    gap_n, p_moon_n = permutation_gap(rn.values, near_n, "new", "full", n=3000)

    # Jevons: do US recessions start at particular solar phases?
    peaks = pd.DatetimeIndex([pd.Timestamp(p) for p, _ in NBER])
    def phase_years(dates):
        lm = pd.Series(min_dates, index=min_dates).reindex(dates, method="ffill")
        return np.clip(((dates - pd.DatetimeIndex(lm.values)).days / 365.25).astype(int), 0, 10)
    rec_ph = phase_years(peaks)
    months = pd.date_range(peaks[0] - pd.DateOffset(years=3), peaks[-1], freq="MS")
    month_ph = phase_years(months)
    expected = np.array([(month_ph == k).mean() for k in range(11)]) * len(peaks)
    observed = np.array([(rec_ph == k).sum() for k in range(11)])
    stat = float(((observed - expected) ** 2 / np.maximum(expected, 1e-9)).sum())
    rng = np.random.default_rng(107)
    sims = []
    for _ in range(5000):
        ph = rng.choice(month_ph, size=len(peaks), replace=False)
        o = np.array([(ph == k).sum() for k in range(11)])
        sims.append(((o - expected) ** 2 / np.maximum(expected, 1e-9)).sum())
    p_jev = float(np.mean(np.array(sims) >= stat))

    # ENSO and farm prices: December ONI vs the next calendar year's change in agricultural prices.
    pk = S.pinksheet_indices()
    agri_col = next(c for c in pk.columns if c.startswith("Agriculture"))
    agri = pk[agri_col].dropna()
    dec = agri[agri.index.month == 12]
    agri_ret = (dec.shift(-1) / dec - 1).dropna() * 100
    oni_dec = oni[oni.index.month == 12].reindex(agri_ret.index)
    state = np.where(oni_dec >= 0.5, "El Niño", np.where(oni_dec <= -0.5, "La Niña", "Neutral"))
    enso_df = pd.DataFrame({"r": agri_ret.values, "s": state}).dropna()
    enso_g = enso_df.groupby("s")["r"]
    p_enso = group_test(enso_df["r"].values, enso_df["s"].values, n=5000)
    enso_order = ["La Niña", "Neutral", "El Niño"]

    # Solar cycle 25 status.
    last_min = min_dates[-1]
    since = smooth[smooth.index > last_min]
    cur_max_d, cur_max = since.idxmax(), float(since.max())
    yrs_in = (ss.index[-1] - last_min).days / 365.25
    nxt_lo = last_min + pd.DateOffset(months=int((lengths.mean() - lengths.std()) * 12))
    nxt_hi = last_min + pd.DateOffset(months=int((lengths.mean() + lengths.std()) * 12))

    panels = [
        P.tiles("Solar cycle 25: where we are", "Based on the 13-month smoothed sunspot number (SILSO).",
                [{"value": f"{last_min:%b %Y}", "label": "cycle 25 began (solar minimum)"},
                 {"value": f"{cur_max:.0f}", "label": f"highest smoothed number so far · {cur_max_d:%b %Y}"},
                 {"value": f"{yrs_in:.1f} yrs", "label": f"into the cycle (typical length {lengths.mean():.1f} ± {lengths.std():.1f})"},
                 {"value": f"{nxt_lo:%Y}–{nxt_hi:%Y}", "label": "expected window for the next minimum"}], wide=True),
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
        P.chart("Do stocks follow the Moon?", f"Average S&P 500 daily return by Moon phase since 1950. Days within 3.5 days of new moon minus full moon: {gap * 252:+.1f}% a year "
                f"(p = {p_moon:.2f}). Same test on the Nifty since 2007: {gap_n * 252:+.1f}% a year (p = {p_moon_n:.2f}).",
                [P.bars(names, P.ys(lunar.mean().values * 252, 1), "Annualised return %", ["--ink" if i in (0, 4) else "--muted" for i in range(8)],
                        err=P.ys(lunar.sem().values * 252, 1))],
                {"yaxis": {"title": {"text": "% per year"}}, "showlegend": False}),
        P.chart("El Niño / La Niña (ONI)", f"Ocean temperature anomaly in the Pacific since 1950. The 2–7 year ENSO band scores {enso:.2f} vs strict bar {r_oni['family']:.2f}. "
                "It is irregular, not clockwork, and matters most for crops and commodity prices.",
                [P.series_line(oni.clip(lower=0), "El Niño", "--bad", fill="tozeroy", width=0.8),
                 P.series_line(oni.clip(upper=0), "La Niña", "--accent", fill="tozeroy", width=0.8)],
                {"yaxis": {"title": {"text": "°C anomaly"}}}),
        P.chart("Jevons' theory: do recessions start at certain solar phases?", f"US recession starts (NBER peaks since 1857) by years since the last solar minimum, "
                f"against the count expected if timing were unrelated. p = {p_jev:.2f}{' — a real pattern' if p_jev < 0.05 else ' — no reliable link'}.",
                [P.bars([str(k) + ("+" if k == 10 else "") for k in range(11)], observed.tolist(), "Recession starts", "--accent-2"),
                 P.line([str(k) + ("+" if k == 10 else "") for k in range(11)], P.ys(expected, 2), "Expected if unrelated", "--ink", 2, dash="dash")],
                {"xaxis": {"title": {"text": "years since solar minimum"}}, "yaxis": {"title": {"text": "count"}}}),
        P.chart("El Niño, La Niña and farm prices", f"Change in the World Bank agriculture price index over the calendar year after each December ENSO reading, {agri_ret.index[0].year}–{agri_ret.index[-1].year}. "
                f"p = {p_enso:.2f}{' before correcting for the five link tests' if p_enso < 0.05 else ' — could be chance'}.",
                [P.bars([f"{k} (n={int(enso_g.count().get(k, 0))})" for k in enso_order], P.ys(enso_g.mean().reindex(enso_order).values, 1), "Avg change %", ["--accent", "--muted", "--bad"],
                        err=P.ys(enso_g.sem().reindex(enso_order).values, 1),
                        )],
                {"yaxis": {"title": {"text": "% change next year"}}, "showlegend": False}),
        P.chart("Atlantic Multidecadal Oscillation", "North Atlantic temperature anomaly since 1856, with a 10-year average. Warm and cool phases last decades "
                "(often quoted as a 60–70 year cycle), but 167 years hold only about 2.5 of them: descriptive.",
                [P.series_line(amo, "Monthly", "--muted@0.4", width=0.6), P.series_line(amo_s, "10-year average", "--c4", width=2)],
                {"yaxis": {"title": {"text": "°C anomaly"}}}),
    ]
    status = "supported" if solar > res["family"] else "mixed"
    enso_txt = ("clears the strict bar" if enso > r_oni["family"] else "beats the loose band only" if enso > 1 else "does not beat red noise")
    names_p = [("solar phase → stocks", p_solar), ("Moon → S&P", p_moon), ("Moon → Nifty", p_moon_n), ("solar phase → recessions (Jevons)", p_jev), ("ENSO → farm prices", p_enso)]
    adj = holm([p for _, p in names_p])
    survivors = [n for (n, _), a in zip(names_p, adj) if a < 0.05]
    links = "don't hold" if not survivors else "mostly don't hold"
    head = (f"The ~11-year solar cycle {'is the clearest cycle in this whole project' if solar > res['family'] else 'is weaker than expected'} "
            f"(strength <b>{solar:.1f}</b> vs strict bar {res['family']:.1f}); ENSO's 2–7 year band {enso_txt} ({enso:.2f}). "
            f"The claimed links to markets and the economy {links}: of five tests (solar → stocks, Moon → S&P and Nifty, Jevons' solar → recessions, ENSO → farm prices), "
            + (f"only {', '.join(survivors)} survive" if survivors else "none survive") + " correction for multiple testing.")
    for p_, r_, m_ in zip(panels, ["now", "support", "key", "support", "support", "support", "support", "support", "support"],
                          [None, None, None, "US", None, None, "US", None, None]):
        P.role(p_, r_, m_)
    adj_d = {n: a for (n, _), a in zip(names_p, adj)}
    claims = [
        P.claim("a10-solar", "The Sun has an ~11-year cycle", "Yes: the clearest cycle on this site.", f"Strength {solar:.1f} vs strict bar {res['family']:.1f}.",
                P.verdict_from_strength(solar, res["family"]), panels[2]["title"], 11, "Global", {"kind": "strength", "value": solar, "bar": res["family"]}),
        P.claim("a10-enso", "El Niño / La Niña recur every 2–7 years", "Yes, irregularly.", f"Strength {enso:.2f} vs strict bar {r_oni['family']:.2f}.",
                P.verdict_from_strength(enso, r_oni["family"]), panels[5]["title"], (2, 7), "Global", {"kind": "strength", "value": enso, "bar": r_oni["family"]}),
        P.claim("a10-amo", "Atlantic temperatures swing on a 60–70 year cycle", "Can't be tested: about 2.5 swings in 167 years.", "Warm and cool phases visible since 1856.",
                "descriptive", panels[8]["title"], (60, 70), "Global"),
        P.claim("a10-solar-stocks", "Stocks follow the solar cycle", "No.", f"{P.fmt_p(p_solar)} (adjusted {P.fmt_p(adj_d['solar phase → stocks'])}).",
                P.verdict_from_p(p_solar, adj_d["solar phase → stocks"]), panels[3]["title"], 11, "US", {"kind": "p", "value": p_solar, "adj": adj_d["solar phase → stocks"]}),
        P.claim("a10-moon-us", "Stocks do better around the new moon (S&P 500)", "No.", f"New minus full moon {gap * 252:+.1f}%/yr, {P.fmt_p(p_moon)}.",
                P.verdict_from_p(p_moon, adj_d["Moon → S&P"]), panels[4]["title"], 29.53 / 365.25, "US", {"kind": "p", "value": p_moon, "adj": adj_d["Moon → S&P"]}),
        P.claim("a10-moon-in", "Stocks do better around the new moon (Nifty)", "No.", f"New minus full moon {gap_n * 252:+.1f}%/yr, {P.fmt_p(p_moon_n)}.",
                P.verdict_from_p(p_moon_n, adj_d["Moon → Nifty"]), panels[4]["title"], 29.53 / 365.25, "India", {"kind": "p", "value": p_moon_n, "adj": adj_d["Moon → Nifty"]}),
        P.claim("a10-jevons", "Recessions follow the sunspot cycle (Jevons)", "No.", f"{P.fmt_p(p_jev)}.",
                P.verdict_from_p(p_jev, adj_d["solar phase → recessions (Jevons)"]), panels[6]["title"], 11, "US",
                {"kind": "p", "value": p_jev, "adj": adj_d["solar phase → recessions (Jevons)"]}),
        P.claim("a10-enso-farm", "El Niño moves farm prices", "Not reliably: El Niño years show bigger rises, but the difference could be chance.",
                f"{P.fmt_p(p_enso)} (adjusted {P.fmt_p(adj_d['ENSO → farm prices'])}).", P.verdict_from_p(p_enso, adj_d["ENSO → farm prices"]), panels[7]["title"],
                None, "Global", {"kind": "p", "value": p_enso, "adj": adj_d["ENSO → farm prices"]}),
    ]
    now_items = [P.now_item("Solar cycle 25", f"{yrs_in:.1f} yrs in", f"Began {last_min:%b %Y}; peak so far {cur_max:.0f} ({cur_max_d:%b %Y}); next minimum expected "
                            f"{nxt_lo:%Y}–{nxt_hi:%Y}. Real cycle, but no proven market effect.", "high", "Global")]
    takeaway = "Natural cycles are real (the Sun's 11-year cycle is the clearest on the site), but none of the claimed links to markets or the economy holds up."
    evidence = f"Solar cycle strength {solar:.1f} vs bar {res['family']:.1f}. Five market/economy links tested; {len(survivors)} survive correction."
    return {"id": "a10", "num": 10, "title": "Natural and astronomical cycles", "question": "Do solar, lunar and climate cycles exist, and do they move markets?",
            "status": status, "headline": head,
            "sources": "SILSO sunspot numbers (Royal Observatory of Belgium); NOAA PSL ONI and AMO indices; Shiller S&P real returns; S&P 500 and Nifty daily via Yahoo Finance; NBER recession dates; World Bank agriculture price index.",
            "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": claims, "now": now_items}
