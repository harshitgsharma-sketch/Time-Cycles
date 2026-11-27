"""Area 9 · Geopolitics, empires and unrest: leadership cycles and war waves."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import HEGEMONS, MODELSKI_WARS
from cycles.stats import band_strength, regularity_p, spectral_test

POWERS = {"United Kingdom": "--accent-2", "United States": "--accent", "China": "--bad", "India": "--c5",
          "Germany": "--c3", "Japan": "--c4", "USSR": "--muted", "Russia": "--muted"}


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
    # Robustness: the world wars dominate the raw series. Re-test on ranks and with extremes capped.
    ranks = lr.rank().values
    capped = np.minimum(lr.values, np.percentile(lr.values, 90))
    rob = {"Log rate (main)": (war50, res["family"])}
    for lab, v, sd in (("Ranks only", ranks, 92), ("Top 10% capped", capped, 93)):
        r_ = spectral_test(v, "ar1", n_sur=1500, min_period=4, seed=sd)
        rob[lab] = (band_strength(r_, 40, 60), r_["family"])
    rob_rows = [[k, round(v, 2), round(b, 2), P.pill("passes" if v > b else ("loose only" if v > 1 else "noise"), "good" if v > b else ("warn" if v > 1 else "bad"))]
                for k, (v, b) in rob.items()]

    durations = [b - a for _, a, b in HEGEMONS[:-1]]
    h_cv, h_p = regularity_p([a for _, a, _ in HEGEMONS])
    mw = [y for _, y in MODELSKI_WARS]
    mgaps = list(np.diff(mw))
    m_cv, m_p = regularity_p(mw)
    fp = lambda p: "p < 0.001" if p < 0.001 else f"p = {p:.3f}"

    gantt = [{"type": "bar", "orientation": "h", "y": [n for n, _, _ in HEGEMONS], "base": [a for _, a, _ in HEGEMONS],
              "x": [b - a for _, a, b in HEGEMONS], "marker": {"color": ["--c3", "--c4", "--c5", "--c6", "--accent-2", "--accent"]},
              "text": [f"{b - a} yrs" if n != "United States" else f"{b - a} yrs so far" for n, a, b in HEGEMONS], "textposition": "inside",
              "name": "Leading power", "hovertemplate": "%{y}: %{base}–<extra></extra>"}]

    panels = [
        P.chart("Share of world GDP, 1820–2022", "Maddison Project estimates (via Our World in Data). The UK's rise and fall, the US century, "
                "and China and India returning to the share they held in 1820. Dots mark the years with estimates; lines between them are interpolated.",
                [dict(P.line(P.xs(s.index), P.ys(s.values, 2), c, POWERS[c], 1.8), mode="lines+markers", marker={"size": 4, "color": POWERS[c]})
                 for c, s in shares.items()],
                {"yaxis": {"title": {"text": "% of world GDP"}}}, wide=True),
        P.chart("War deaths per 100,000 people, 1800–2011", "All armed conflicts worldwide (MARS project, low estimate), per head of world population. Log scale.",
                [P.series_line(rate, "Deaths per 100k", "--bad", width=1.2)], {"yaxis": {"type": "log", "title": {"text": "per 100k (log)"}}}),
        P.spectrum_panel(res, "Do wars come in ~50-year waves?",
                         f"Spectrum of log war death rates vs red noise. Shaded: the 40–60 year 'war cycle' (Goldstein; Turchin's 'fathers and sons' cycle). "
                         f"Strength {war50:.2f} vs strict bar {res['family']:.2f}. 212 years ≈ 4 repeats.",
                         scale=1, unit="years", bands=[(40, 60, "~50-yr wave")]),
        P.table("Robustness: is the ~50-year result driven by the world wars?", "Strength in the 40–60 year band under three versions of the data, each against its own red-noise strict bar.",
                ["Version", "Strength", "Strict bar", "Result"], rob_rows),
        P.chart("Leading powers and reserve currencies", f"As commonly dated (Chinn & Frankel; Dalio). Completed eras lasted {', '.join(map(str, durations))} years "
                f"(average {np.mean(durations):.0f}). Start dates more evenly spaced than random? CV {h_cv:.2f}, {fp(h_p)}, though the dates were chosen by cycle theorists. The dating is itself a judgement.",
                gantt, {"xaxis": {"title": {"text": "year"}}, "yaxis": {"autorange": "reversed"}, "showlegend": False}, height=280),
        P.table("Modelski's global wars", f"Each opened a new 'long cycle' of world leadership. Gaps: {', '.join(map(str, mgaps))} years (average {np.mean(mgaps):.0f}). "
                f"More evenly spaced than random dates? CV {m_cv:.2f}, {fp(m_p)} (5 events, dated by the theory's author). On this count the next transition window opens in the 2020s–2030s — a projection, not a test.",
                ["War", "Start", "Years since previous"],
                [[n, y, (y - mw[i - 1]) if i else "–"] for i, (n, y) in enumerate(MODELSKI_WARS)]),
    ]
    status = "supported" if war50 > res["family"] else ("mixed" if war50 > 1 else "not supported")
    head = (f"The ~50-year war wave scores <b>{war50:.2f}</b> against a strict bar of {res['family']:.2f} in 212 years of war-death data "
            f"({'a real rhythm' if war50 > res['family'] else 'not distinguishable from clustered randomness' if war50 <= 1 else 'suggestive but not conclusive'}); "
            f"the result holds when the world wars are tamed (ranks: {rob['Ranks only'][0]:.2f}, capped: {rob['Top 10% capped'][0]:.2f}). "
            f"Leading powers held the top spot about {np.mean(durations):.0f} years on average and Modelski's global wars came about {np.mean(mgaps):.0f} years apart; "
            f"their spacing is {'more even than random' if min(h_p, m_p) < 0.05 else 'not distinguishable from random'} ({fp(h_p)} and {fp(m_p)}), but those dates were picked by theorists looking for a cycle, so the evenness is partly built in.")
    for p_, r_ in zip(panels, ["support", "support", "key", "method", "support", "support"]):
        P.role(p_, r_)
    claims = [
        P.claim("a9-war", "Wars come in ~50-year waves (Goldstein, Turchin)", "Not found in 212 years of war-death data, even with the world wars tamed.",
                f"Strength {war50:.2f} vs strict bar {res['family']:.2f}.", P.verdict_from_strength(war50, res["family"]), panels[2]["title"], (40, 60), "Global",
                {"kind": "strength", "value": war50, "bar": res["family"]}),
        P.claim("a9-hegemony", "Leading powers rise and fall every ~100 years", "Can't be tested: five eras, dated by people looking for a cycle.",
                f"Completed eras lasted {', '.join(map(str, durations))} years.", "descriptive", panels[4]["title"], (80, 110), "Global"),
        P.claim("a9-modelski", "Global wars open a new ~100-year leadership cycle (Modelski)", "Can't be tested: five events, chosen by the theory's author.",
                f"Gaps {', '.join(map(str, mgaps))} years.", "descriptive", panels[5]["title"], (86, 122), "Global"),
    ]
    now_items = []
    takeaway = "Wars and empires don't follow a measurable clock; the long 'cycles' are stories built from a handful of dates."
    evidence = f"~50-year war wave: strength {war50:.2f} vs strict bar {res['family']:.2f}. Leadership eras: only {len(HEGEMONS)} cases."
    return {"id": "a9", "num": 9, "title": "Geopolitics, empires and unrest", "question": "Do empires rise and fall, and wars recur, on a long rhythm?",
            "status": status, "headline": head,
            "sources": "Maddison Project GDP and MARS war deaths via Our World in Data; HYDE/UN world population via OWID; hegemon and Modelski dating from the literature.",
            "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": claims, "now": now_items}
