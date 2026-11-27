"""Area 1 · Cycle lab: how to tell a real cycle from noise, shown on synthetic data."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles.stats import spectral_test


def build():
    rng = np.random.default_rng(2026)
    n = 1000  # weeks
    t = np.arange(n)
    steps = rng.normal(0.0015, 0.022, n)
    walk = np.cumsum(steps)
    planted = walk + 0.06 * np.sin(2 * np.pi * t / 40)          # random walk + real 40-week cycle
    smoothed = pd.Series(rng.normal(0, 1, n)).rolling(20).sum().dropna().values  # pure noise, smoothed

    r_walk = spectral_test(walk, "rw", n_sur=600, min_period=8, seed=11)
    r_plant = spectral_test(planted, "rw", n_sur=600, min_period=8, seed=12)

    # How often does a pure random walk show a "significant" cycle somewhere?
    trials, per_band, strict = 120, 0, 0
    for i in range(trials):
        w = np.cumsum(rng.normal(0.0015, 0.022, 520))
        r = spectral_test(w, "rw", n_sur=200, min_period=8, seed=100 + i)
        per_band += any(p["beats_band"] for p in r["peaks"])
        strict += any(p["beats_family"] for p in r["peaks"])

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
        P.tiles("The multiple-testing trap", f"Out of {trials} pure random walks (10 years of weekly data each), how many show at least one cycle that looks 'significant'?",
                [{"value": f"{per_band / trials:.0%}", "label": "beat the per-length 95% band", "tone": "bad"},
                 {"value": f"{strict / trials:.0%}", "label": "beat the strict bar", "tone": "good"},
                 {"value": "5%", "label": "what a fair test should give"}]),
        P.note("The testing recipe used on every page",
               "<ol><li><b>Pick the right noise.</b> Prices wander like random walks; growth rates and indices behave like red noise. "
               "Each page compares against the right one.</li>"
               "<li><b>Use the strict bar.</b> Checking hundreds of cycle lengths guarantees some false hits. Only peaks above the red dashed line count as <i>supported</i>; "
               "peaks only above the grey band are <i>mixed</i>.</li>"
               "<li><b>Need repeats.</b> A cycle must repeat at least 3 times in the data to be tested at all; longer ones are shown as <i>descriptive</i>.</li>"
               "<li><b>Test out of sample.</b> Fit on the past, predict the later period, compare with chance.</li>"
               "<li><b>Don't smooth first.</b> Moving averages and annual sums create cycles out of nothing (bottom series above).</li></ol>"),
    ]
    status = "supported" if (r_plant["peaks"] and r_plant["peaks"][0]["beats_family"] and not any(p["beats_family"] for p in r_walk["peaks"])) else "mixed"
    return {
        "id": "a1", "num": 1, "title": "Cycle lab",
        "question": "How do we tell a real cycle from a pattern our eyes invent?",
        "status": "method", "headline": f"Naive tests flag a 'cycle' in {per_band / trials:.0%} of pure random walks; the strict bar cuts that to {strict / trials:.0%}. "
                                         f"The planted 40-week cycle is {'caught' if status == 'supported' else 'only partly caught'}.",
        "sources": "Synthetic data generated in code (seeded, reproducible).",
        "panels": panels,
    }
