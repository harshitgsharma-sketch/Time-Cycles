"""Area 2 · Economic waves: Kitchin, Juglar, Kuznets, Kondratiev."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import KWAVE, NBER, NBER_FIRST_TROUGH
from cycles.stats import band_strength, spectral_test

BANDS = [(3, 5, "Kitchin"), (7, 11, "Juglar"), (15, 25, "Kuznets")]


def build():
    ip = S.oecd_ip_us()
    y = np.log(ip.values)
    res = spectral_test(y, "rw", n_sur=800, min_period=12, seed=21)  # months
    strength = {lab: band_strength(res, lo * 12, hi * 12) for lo, hi, lab in BANDS}

    # Expansion lengths from the NBER chronology.
    troughs = [NBER_FIRST_TROUGH] + [t for _, t in NBER]
    peaks = [p for p, _ in NBER]
    exp = [(pd.Timestamp(peaks[i]) - pd.Timestamp(troughs[i])).days / 30.44 for i in range(len(peaks))]
    exp_start = [troughs[i][:4] for i in range(len(peaks))]
    cv = float(np.std(exp) / np.mean(exp))
    post = [e for e, s in zip(exp, exp_start) if int(s) >= 1945]
    cv_post = float(np.std(post) / np.mean(post))

    sh = S.shiller_monthly()
    infl = (sh["cpi"].pct_change(120).add(1) ** 0.1 - 1) * 100

    def fmt(r):
        return P.pill(f"{r:.2f}", "good" if r > res["family"] else ("warn" if r > 1 else "bad"))

    panels = [
        P.chart("US industrial production since 1919", "Monthly index (log scale) with NBER recessions shaded. The economy's real output is the cleanest long series for business cycles.",
                [P.series_line(ip, "Industrial production", "--ink", width=1.3)],
                {"yaxis": {"type": "log"}}, P.recessions("1919-01-01"), wide=True),
        P.spectrum_panel(res, "Which business-cycle lengths beat noise?",
                         "Spectrum of log industrial production vs random walks built from its own monthly changes. Shaded: the classic Kitchin, Juglar and Kuznets ranges.",
                         scale=12, unit="years", bands=BANDS),
        P.table("Classic waves, tested", "Strength = best peak in the range ÷ noise band. Above 1 beats the loose band; the strict bar is "
                f"{res['family']:.2f}. Kondratiev (45–60 yrs) can't be tested: 105 years of data hold barely two waves.",
                ["Wave", "Range", "Driver (theory)", "Strength"],
                [["Kitchin", "3–5 yrs", "Inventories", fmt(strength["Kitchin"])],
                 ["Juglar", "7–11 yrs", "Business investment", fmt(strength["Juglar"])],
                 ["Kuznets", "15–25 yrs", "Building, migration", fmt(strength["Kuznets"])],
                 ["Kondratiev", "45–60 yrs", "Technology waves", P.pill("untestable", "none")]]),
        P.chart("How long do expansions last?", f"Months from each NBER trough to the next peak, 1854–2020. If the economy kept time, bars would be similar. "
                f"Spread (CV) = {cv:.2f} overall and {cv_post:.2f} since 1945; a pure-chance process gives about 1.0.",
                [P.bars(exp_start, P.ys(exp, 1), "Expansion length (months)", "--accent")],
                {"xaxis": {"type": "category", "tickangle": -60, "title": {"text": "expansion starting"}}, "yaxis": {"title": {"text": "months"}}, "showlegend": False}),
        P.chart("Kondratiev long wave: rates and inflation since 1871",
                "US 10-year rate and 10-year average inflation (Shiller). Shading: the commonly cited long-wave up and down phases. "
                "Roughly 2.5 waves in 150 years — a story, not a test.",
                [P.series_line(sh["gs10"].dropna(), "10-year rate %", "--accent"),
                 P.series_line(infl.dropna(), "10-yr avg inflation %", "--accent-2"),
                 P.legend_swatch("Upwave (commonly dated)", "--good@0.25")],
                {"yaxis": {"title": {"text": "% per year"}}},
                [P.vrect(f"{a}-01-01", f"{b}-01-01", "--good@0.12") for k, a, b in KWAVE if k == "Upwave"], wide=True),
    ]

    best = max(strength, key=strength.get)
    status = "supported" if strength[best] > res["family"] else ("mixed" if strength[best] > 1 else "not supported")
    head = (f"Strongest classic wave in US output: <b>{best}</b> (strength {strength[best]:.2f} vs strict bar {res['family']:.2f}). "
            f"Expansions vary wildly in length (CV {cv:.2f}), so recessions don't arrive on a timetable. Kondratiev is too long to test.")
    return {"id": "a2", "num": 2, "title": "Economic waves", "question": "Do economies expand and contract in regular waves?",
            "status": status, "headline": head,
            "sources": "OECD industrial production via DBnomics (1919–2023); NBER business cycle dates; Shiller long-run data (Yale).",
            "panels": panels}
