"""Area 9 · Geopolitics, empires and unrest: leadership cycles and war waves."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import HEGEMONS, MODELSKI_WARS
from cycles.stats import band_strength, spectral_test

POWERS = {"United Kingdom": "--accent-2", "United States": "--accent", "China": "--bad", "India": "--c5",
          "Germany": "--c3", "Japan": "--c4", "USSR": "--muted"}


def build():
    gdp = S.owid("gdp-maddison-project-database")
    world = gdp[gdp["entity"] == "World"].set_index("year")["gdp"]
    world = world[world.index >= 1820]
    shares = {}
    for c in POWERS:
        s = gdp[gdp["entity"] == c].set_index("year")["gdp"]
        s = (s.reindex(world.index) / world * 100).dropna()
        if len(s):
            shares[c] = s

    mars = S.owid("deaths-in-wars-project-mars")
    w = mars[mars["entity"] == "World"].set_index("year")
    deaths = w.iloc[:, 2:].sum(axis=1)
    pop = S.owid("population-long-run-with-projections")
    pop = pop[pop["entity"] == "World"].set_index("year")["population_historical"]
    pop = pop.reindex(range(int(deaths.index.min()), int(deaths.index.max()) + 1)).interpolate()
    rate = (deaths / pop.reindex(deaths.index) * 1e5).dropna()
    lr = np.log10(rate + 0.1)
    res = spectral_test(lr.values, "ar1", n_sur=1500, min_period=4, seed=91)
    war50 = band_strength(res, 40, 60)

    durations = [b - a for _, a, b in HEGEMONS[:-1]]
    mw = [y for _, y in MODELSKI_WARS]
    mgaps = list(np.diff(mw))

    gantt = [{"type": "bar", "orientation": "h", "y": [n for n, _, _ in HEGEMONS], "base": [a for _, a, _ in HEGEMONS],
              "x": [b - a for _, a, b in HEGEMONS], "marker": {"color": ["--c3", "--c4", "--c5", "--c6", "--accent-2", "--accent"]},
              "text": [f"{b - a} yrs" if n != "United States" else f"{b - a} yrs so far" for n, a, b in HEGEMONS], "textposition": "inside",
              "name": "Leading power", "hovertemplate": "%{y}: %{base}–<extra></extra>"}]

    panels = [
        P.chart("Share of world GDP, 1820–2022", "Maddison Project estimates (via Our World in Data). The UK's rise and fall, the US century, "
                "and China and India returning to the share they held in 1820.",
                [P.line(P.xs(s.index), P.ys(s.values, 2), c, POWERS[c], 1.8) for c, s in shares.items()],
                {"yaxis": {"title": {"text": "% of world GDP"}}}, wide=True),
        P.chart("War deaths per 100,000 people, 1800–2011", "All armed conflicts worldwide (MARS project, low estimate), per head of world population. Log scale.",
                [P.series_line(rate, "Deaths per 100k", "--bad", width=1.2)], {"yaxis": {"type": "log", "title": {"text": "per 100k (log)"}}}),
        P.spectrum_panel(res, "Do wars come in ~50-year waves?",
                         f"Spectrum of log war death rates vs red noise. Shaded: the 40–60 year 'war cycle' (Goldstein; Turchin's 'fathers and sons' cycle). "
                         f"Strength {war50:.2f} vs strict bar {res['family']:.2f}. 212 years ≈ 4 repeats.",
                         scale=1, unit="years", bands=[(40, 60, "~50-yr wave")]),
        P.chart("Leading powers and reserve currencies", f"As commonly dated (Chinn & Frankel; Dalio). Completed eras lasted {', '.join(map(str, durations))} years "
                f"(average {np.mean(durations):.0f}). Descriptive: the dating is itself a judgement.",
                gantt, {"xaxis": {"title": {"text": "year"}}, "yaxis": {"autorange": "reversed"}, "showlegend": False}, height=280),
        P.table("Modelski's global wars", f"Each opened a new 'long cycle' of world leadership. Gaps: {', '.join(map(str, mgaps))} years (average {np.mean(mgaps):.0f}). "
                "On this count the next transition window opens in the 2020s–2030s — a projection, not a test.",
                ["War", "Start", "Years since previous"],
                [[n, y, (y - mw[i - 1]) if i else "–"] for i, (n, y) in enumerate(MODELSKI_WARS)]),
    ]
    status = "supported" if war50 > res["family"] else ("mixed" if war50 > 1 else "not supported")
    head = (f"The ~50-year war wave scores <b>{war50:.2f}</b> against a strict bar of {res['family']:.2f} in 212 years of war-death data "
            f"({'a real rhythm' if war50 > res['family'] else 'not distinguishable from clustered randomness' if war50 <= 1 else 'suggestive but not conclusive'}). "
            f"Leading powers have held the top spot for about {np.mean(durations):.0f} years on average, and Modelski's global wars came about "
            f"{np.mean(mgaps):.0f} years apart. Both are descriptive: too few cases to test.")
    return {"id": "a9", "num": 9, "title": "Geopolitics, empires and unrest", "question": "Do empires rise and fall, and wars recur, on a long rhythm?",
            "status": status, "headline": head,
            "sources": "Maddison Project GDP and MARS war deaths via Our World in Data; HYDE/UN world population via OWID; hegemon and Modelski dating from the literature.",
            "panels": panels}
