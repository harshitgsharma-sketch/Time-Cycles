"""Area 1 · Cycle lab: how to tell a real cycle from noise, shown on synthetic data."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles.stats import binom_ci, spectral_test

STEP_SD = 0.022  # weekly volatility of the fake prices (about 16% a year)


def _walk(rng, n):
    return np.cumsum(rng.normal(0.0015, STEP_SD, n))


def _cycle(n, amp, period=40, drift=0.0, rng=None):
    """Sine wave whose period can wander (drift = sd of random phase steps, in radians per week)."""
    phase = 2 * np.pi * np.arange(n) / period
    if drift and rng is not None:
        phase = phase + np.cumsum(rng.normal(0, drift, n))
    return amp * np.sin(phase)


def _hit(res, period=40, tol=0.15):
    return any(p["beats_family"] and abs(p["period"] / period - 1) <= tol for p in res["peaks"])


def build():
    rng = np.random.default_rng(2026)
    n = 1000
    walk = _walk(rng, n)
    planted = walk + _cycle(n, 0.06)
    smoothed = pd.Series(rng.normal(0, 1, n)).rolling(20).sum().dropna().values

    r_walk = spectral_test(walk, "rw", n_sur=800, min_period=8, seed=11)
    r_plant = spectral_test(planted, "rw", n_sur=800, min_period=8, seed=12)
    r_smooth = spectral_test(smoothed, "ar1", n_sur=800, min_period=8, seed=13)
    # The trap: test the smoothed series against *white* noise, as a naive analyst would.
    white = rng.normal(0, smoothed.std(), (800, len(smoothed)))
    from cycles.stats import _pgram  # local use: naive white-noise band
    nfft = 8 * len(smoothed)
    f, ps = _pgram(smoothed, nfft)
    keep = (f > 0) & (1 / np.where(f > 0, f, np.inf) >= 8) & (f >= 3 / len(smoothed))
    wband = np.percentile(np.array([_pgram(w, nfft)[1][keep] for w in white]), 95, axis=0)
    naive_hits = float((ps[keep] / wband).max())

    # False positives on pure random walks: 10 years of weekly data each.
    trials, per_band, strict = 300, 0, 0
    for i in range(trials):
        r = spectral_test(_walk(rng, 520), "rw", n_sur=400, min_period=8, seed=100 + i)
        per_band += any(p["beats_band"] for p in r["peaks"])
        strict += any(p["beats_family"] for p in r["peaks"])
    pb_lo, pb_hi = binom_ci(per_band, trials)
    st_lo, st_hi = binom_ci(strict, trials)

    # Power: how big must a 40-week cycle be to be found? Steady vs drifting period.
    amps = [0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.14]
    k = 30
    steady, drifting = [], []
    for a in amps:
        hs = hd = 0
        for j in range(k):
            base = _walk(rng, 520)
            hs += _hit(spectral_test(base + _cycle(520, a), "rw", n_sur=250, min_period=8, seed=500 + j))
            hd += _hit(spectral_test(base + _cycle(520, a, drift=0.12, rng=rng), "rw", n_sur=250, min_period=8, seed=900 + j))
        steady.append(hs / k)
        drifting.append(hd / k)
    amp_pct = [round(a / STEP_SD, 2) for a in amps]  # amplitude in units of one week's volatility
    need = next((a for a, s in zip(amp_pct, steady) if s >= 0.8), None)
    need_d = next((a for a, s in zip(amp_pct, drifting) if s >= 0.8), None)
    if need_d is None:
        drift_txt = "a drifting cycle is not reliably found even at the largest size tried"
    elif need and need_d > need * 1.25:
        drift_txt = f"a drifting cycle needs about {need_d}× ({need_d / need:.1f} times as big)"
    else:
        drift_txt = f"a drifting cycle needs about {need_d}×, similar"

    weeks = list(range(n))
    panels = [
        P.chart("Three fake price series", "All three are generated. Only the middle one contains a real cycle (40 weeks). "
                "The bottom one is pure noise passed through a 20-week moving sum, which is enough to make it look rhythmic (the Slutsky–Yule effect).",
                [P.line(weeks, P.ys(walk), "Random walk", "--ink", 1.2),
                 P.line(weeks, P.ys(planted + 0.6), "Walk + 40-week cycle (shifted up)", "--accent", 1.2),
                 P.line(weeks[19:], P.ys(smoothed / 40 - 0.6), "Smoothed noise (shifted down)", "--accent-2", 1.2)],
                {"xaxis": {"title": {"text": "week"}}, "yaxis": {"showticklabels": False}}, wide=True),
        P.spectrum_panel(r_walk, "Spectrum: random walk", "No real cycle exists here. Any peak that pokes above the grey band is luck. "
                         "The red dashed line is the strict bar: how high the single highest random peak goes 95% of the time.",
                         scale=1, unit="weeks", marks=[(40, "40w")]),
        P.spectrum_panel(r_plant, "Spectrum: walk + 40-week cycle", "The planted 40-week cycle should stand out above both the band and the strict bar.",
                         scale=1, unit="weeks", marks=[(40, "40w")]),
        P.spectrum_panel(r_smooth, "Spectrum: smoothed noise, tested properly",
                         f"Against white noise, the smoothed series' biggest peak is {naive_hits:.0f}× the noise band, a false 'discovery'. "
                         "Against red noise (the right model for smoothed data), it is correctly rejected.",
                         scale=1, unit="weeks"),
        P.chart("How big must a cycle be to be found?", "Share of 40 trials (10 years of weekly data) where the strict test finds a planted 40-week cycle, "
                "by cycle size (in multiples of one week's typical move). The drifting cycle's timing wanders by about one radian per cycle, as real market cycles do."
                + (f" For 80% detection a steady cycle needs about {need}× a week's move; {drift_txt}." if need else ""),
                [P.line(amp_pct, steady, "Steady 40-week cycle", "--accent", 2), P.line(amp_pct, drifting, "Drifting cycle", "--accent-2", 2, dash="dash")],
                {"xaxis": {"title": {"text": "cycle amplitude ÷ weekly volatility"}}, "yaxis": {"title": {"text": "detection rate"}, "range": [0, 1.05], "tickformat": ".0%"}}),
        P.tiles("The multiple-testing trap", f"Out of {trials} pure random walks (10 years of weekly data each), how many show at least one cycle that looks 'significant'? "
                "Ranges are 95% intervals.",
                [{"value": f"{per_band / trials:.0%}", "label": f"beat the per-length band ({pb_lo:.0%}–{pb_hi:.0%})", "tone": "bad"},
                 {"value": f"{strict / trials:.0%}", "label": f"beat the strict bar ({st_lo:.0%}–{st_hi:.0%})", "tone": "good" if st_lo <= 0.05 else "bad"},
                 {"value": "5%", "label": "what a fair test should give"}]),
        P.note("The testing recipe used on every page",
               "<ol><li><b>Pick the right noise.</b> Prices wander like random walks with momentum; growth rates and indices behave like red noise. "
               "Each page compares against the right one.</li>"
               "<li><b>Use the strict bar.</b> Checking hundreds of cycle lengths guarantees some false hits. Only peaks above the red dashed line count as <i>supported</i>; "
               "peaks only above the grey band are <i>mixed</i>.</li>"
               "<li><b>Need repeats.</b> A cycle must repeat at least 3 times in the data to be tested at all; longer ones are shown as <i>descriptive</i>.</li>"
               "<li><b>Correct for many tests.</b> When a page runs several tests, p-values are Holm-adjusted.</li>"
               "<li><b>No look-ahead.</b> Percentiles and signals use only data available at the time.</li>"
               "<li><b>Test out of sample.</b> Fit on the past, predict the later period, compare with chance.</li>"
               "<li><b>Don't smooth first.</b> Moving averages and annual sums create cycles out of nothing (panel 4).</li></ol>", wide=True),
    ]
    for p_, r_ in zip(panels, ["support", "support", "support", "support", "support", "key", "key"]):
        P.role(p_, r_)
    takeaway = "Most 'cycles' people see in charts are noise. This page shows how every other page separates real cycles from patterns the eye invents."
    evidence = (f"A naive test finds a cycle in {per_band / trials:.0%} of pure random walks; the strict bar used across this site lets through "
                f"{strict / trials:.0%}, as a fair test should.")
    return {
        "id": "a1", "num": 1, "title": "Cycle lab",
        "question": "How do we tell a real cycle from a pattern our eyes invent?",
        "status": "method",
        "headline": f"Naive tests flag a 'cycle' in {per_band / trials:.0%} of pure random walks; the strict bar holds that to {strict / trials:.0%} "
                    f"({st_lo:.0%}–{st_hi:.0%}). The flip side: a cycle has to be fairly large to be found"
                    + (f" (about {need}× a week's typical move for 80% detection)" if need else "") + f"; {drift_txt}.",
        "sources": "Synthetic data generated in code (seeded, reproducible).",
        "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": [], "now": [],
    }
