"""Area 2 · Economic waves: Kitchin, Juglar, Kuznets, Kondratiev."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import KWAVE, NBER, NBER_FIRST_TROUGH
from cycles.stats import band_strength, spectral_test

BANDS = [(3, 5, "Kitchin"), (7, 11, "Juglar"), (15, 25, "Kuznets")]
COUNTRIES = {"USA": "United States", "GBR": "United Kingdom", "JPN": "Japan", "DEU": "Germany",
             "FRA": "France", "ITA": "Italy", "CAN": "Canada"}


def _fmt(r, bar):
    if not np.isfinite(r):
        return P.pill("too short", "none")
    return P.pill(f"{r:.2f}", "good" if r > bar else ("warn" if r > 1 else "bad"))


def _hazard(starts, lengths, still_running_months=None):
    """Chance an expansion ends within the next 12 months, by its current age (years)."""
    buckets = [(0, 2), (2, 4), (4, 6), (6, 8), (8, 99)]
    out = []
    for lo, hi in buckets:
        at_risk = ended = 0
        for L in lengths:
            for age in range(lo * 12, min(hi * 12, int(L))):
                at_risk += 1
                ended += (L - age) <= 12
        out.append((f"{lo}–{hi} yrs" if hi < 99 else f"{lo}+ yrs", ended / at_risk if at_risk else np.nan, at_risk))
    return out


def build():
    ip = S.oecd_ip_us()
    y = np.log(ip.values)
    res = spectral_test(y, "rw", n_sur=800, min_period=12, seed=21)  # months
    strength = {lab: band_strength(res, lo * 12, hi * 12) for lo, hi, lab in BANDS}
    # Robustness: monthly growth against red noise.
    g = np.diff(y)
    res_g = spectral_test(g, "ar1", n_sur=800, min_period=12, seed=22)
    strength_g = {lab: band_strength(res_g, lo * 12, hi * 12) for lo, hi, lab in BANDS}

    # Other countries.
    rows, wins = [], {lab: 0 for _, _, lab in BANDS}
    for code, name in COUNTRIES.items():
        try:
            s = S.oecd_ip(code)
        except Exception:
            continue
        r = res if code == "USA" else spectral_test(np.log(s.values), "rw", n_sur=500, min_period=12, seed=sum(map(ord, code)))
        vals = {lab: band_strength(r, lo * 12, hi * 12) for lo, hi, lab in BANDS}
        for lab, v in vals.items():
            wins[lab] += bool(np.isfinite(v) and v > r["family"])
        rows.append([name, f"{s.index[0].year}–{s.index[-1].year}"] + [_fmt(vals[lab], r["family"]) for _, _, lab in BANDS] + [round(r["family"], 2)])

    # Expansion and contraction lengths from the NBER chronology.
    troughs = [NBER_FIRST_TROUGH] + [t for _, t in NBER]
    peaks = [p for p, _ in NBER]
    exp = [(pd.Timestamp(peaks[i]) - pd.Timestamp(troughs[i])).days / 30.44 for i in range(len(peaks))]
    con = [(pd.Timestamp(t) - pd.Timestamp(p)).days / 30.44 for p, t in NBER]
    exp_start = [troughs[i][:4] for i in range(len(peaks))]
    cv = float(np.std(exp) / np.mean(exp))
    post = [e for e, s in zip(exp, exp_start) if int(s) >= 1945]
    haz_all = _hazard(exp_start, exp)
    haz_post = _hazard([s for s in exp_start if int(s) >= 1945], post)

    sh = S.shiller_monthly()
    infl = (sh["cpi"].pct_change(120).add(1) ** 0.1 - 1) * 100

    panels = [
        P.chart("US industrial production since 1919", "Monthly index (log scale) with NBER recessions shaded.",
                [P.series_line(ip, "Industrial production", "--ink", width=1.3)],
                {"yaxis": {"type": "log"}}, P.recessions("1919-01-01"), wide=True),
        P.spectrum_panel(res, "Which business-cycle lengths beat noise? (US)",
                         "Spectrum of log US industrial production vs random walks with the same monthly moves and momentum. Shaded: Kitchin, Juglar and Kuznets ranges.",
                         scale=12, unit="years", bands=BANDS),
        P.table("Classic waves across seven economies", "Strength = best peak in the range ÷ noise band; last column is each country's strict bar. "
                "Green = clears the strict bar, amber = beats the loose band only. A real wave should show up in most countries.",
                ["Country", "Data", "Kitchin 3–5y", "Juglar 7–11y", "Kuznets 15–25y", "Strict bar"], rows, wide=True),
        P.table("Robustness: two noise models (US)", "Same question, different assumption about what 'random' looks like. A real cycle should pass under both.",
                ["Wave", "Levels vs random walk", "Growth vs red noise"],
                [[lab, _fmt(strength[lab], res["family"]), _fmt(strength_g[lab], res_g["family"])] for _, _, lab in BANDS] +
                [["Kondratiev 45–60y", P.pill("untestable", "none"), P.pill("untestable", "none")]]),
        P.chart("Do expansions 'die of old age'?", "Chance that a US expansion ends within the next 12 months, by how old it already is. "
                "A clock-like cycle would show this rising steeply; flat bars mean the economy has no internal timer.",
                [P.bars([h[0] for h in haz_all], P.ys([h[1] * 100 for h in haz_all], 1), "1854–2020", "--muted"),
                 P.bars([h[0] for h in haz_post], P.ys([h[1] * 100 for h in haz_post], 1), "Since 1945", "--accent")],
                {"yaxis": {"title": {"text": "% chance of ending within 12 months"}}}),
        P.chart("Expansions and contractions since 1854", f"Months from each trough to the next peak (up) and peak to trough (down). Spread of expansions (CV) = {cv:.2f}.",
                [P.bars(exp_start, P.ys(exp, 1), "Expansion (months)", "--accent"),
                 P.bars(exp_start, P.ys([-c for c in con], 1), "Contraction that followed (months)", "--accent-2")],
                {"barmode": "relative", "xaxis": {"type": "category", "tickangle": -60}, "yaxis": {"title": {"text": "months"}}}),
        P.chart("Kondratiev long wave: rates and inflation since 1871",
                "US 10-year rate and 10-year average inflation (Shiller). Shading: commonly cited long-wave upwaves. Roughly 2.5 waves in 150 years — a story, not a test.",
                [P.series_line(sh["gs10"].dropna(), "10-year rate %", "--accent"),
                 P.series_line(infl.dropna(), "10-yr avg inflation %", "--accent-2"),
                 P.legend_swatch("Upwave (commonly dated)", "--good@0.25")],
                {"yaxis": {"title": {"text": "% per year"}}},
                [P.vrect(f"{a}-01-01", f"{b}-01-01", "--good@0.12") for k, a, b in KWAVE if k == "Upwave"], wide=True),
    ]

    n_c = len(rows)
    best = max(wins, key=wins.get)
    status = "supported" if wins[best] >= n_c / 2 else ("mixed" if wins[best] >= 1 else "not supported")
    young, old = haz_post[0][1], haz_post[3][1]
    head = (f"Across {n_c} economies, the classic waves rarely clear the strict bar: Kitchin in {wins['Kitchin']}, Juglar in {wins['Juglar']}, "
            f"Kuznets in {wins['Kuznets']} of {n_c}. "
            + ("Recession risk barely changes as an expansion ages" if old / young < 1.3 else
               "Recession risk rises only modestly as an expansion ages" if old / young < 2.5 else "Recession risk rises clearly as an expansion ages")
            + f": since 1945 the 12-month chance of ending is {young:.0%} at 0–2 years and {old:.0%} at 6–8 years — no fixed timer. Kondratiev is too long to test.")
    for p_, r_ in zip(panels, ["support", "support", "key", "method", "support", "support", "support"]):
        P.role(p_, r_)
    t_c = panels[2]["title"]
    claims = []
    for (lo_, hi_, lab), drv in zip(BANDS, ["inventories", "business investment", "building and migration"]):
        w = wins[lab]
        v = "supported" if w >= n_c / 2 else ("mixed" if w >= 1 else "not supported")
        claims.append(P.claim(f"a2-{lab.lower()}", f"{lab} wave ({lo_}–{hi_} years, driven by {drv})",
                              f"{'Holds up' if v == 'supported' else 'Shows up in a few economies only' if v == 'mixed' else 'Not found'} in industrial output.",
                              f"Clears the strict bar in {w} of {n_c} economies.", v, t_c, (lo_, hi_),
                              metric={"kind": "strength", "value": strength[lab], "bar": res["family"]}))
    claims.append(P.claim("a2-kondratiev", "Kondratiev long wave (45–60 years)", "Too long to test: about two waves in the available data.",
                          "Only 2–2.5 repeats since 1871.", "descriptive", panels[6]["title"], (45, 60)))
    ratio_age = old / young
    claims.append(P.claim("a2-timer", "Recessions arrive on a timetable", "No: expansions vary hugely in length and don't 'die of old age'.",
                          f"Since 1945 the chance an expansion ends within a year is {young:.0%} at 0–2 years old and {old:.0%} at 6–8 years.",
                          "not supported" if ratio_age < 2.5 else "mixed", panels[4]["title"], None))
    takeaway = "Economies don't run on a fixed clock: none of the classic business-cycle waves stands out from noise across seven economies."
    evidence = (f"Kitchin, Juglar and Kuznets clear the strict bar in {wins['Kitchin']}, {wins['Juglar']} and {wins['Kuznets']} of {n_c} economies; "
                f"expansion lengths vary widely (CV {cv:.2f}).")
    now_items = []
    return {"id": "a2", "num": 2, "title": "Economic waves", "question": "Do economies expand and contract in regular waves?",
            "status": status, "headline": head,
            "sources": "OECD industrial production via DBnomics (7 countries, to 2023); NBER business cycle dates; Shiller long-run data (Yale).",
            "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": claims, "now": now_items}
