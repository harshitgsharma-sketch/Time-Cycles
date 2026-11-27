"""Area 3 · Credit and debt cycles: Minsky, Kindleberger, Dalio, BIS financial cycle."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import BANKING_CRISES
from cycles.stats import band_strength, spectral_test

NAMES = {"US": "United States", "JP": "Japan", "GB": "United Kingdom", "CN": "China", "IN": "India"}
COLORS = {"US": "--accent", "JP": "--accent-2", "GB": "--c3", "CN": "--c4", "IN": "--c5"}


def build():
    tc = S.bis("WS_TC", "2.0", "Q.US+IN+JP+CN+GB.P.A.M.770.A", "bis_tc.csv")
    gap = S.bis("WS_CREDIT_GAP", "1.0", "Q.US+IN+JP+GB+CN.P.A.A+B+C", "bis_gap.csv")
    ratio = {c: g.set_index("date")["value"].dropna().sort_index() for c, g in tc.groupby("BORROWERS_CTY")}
    gaps = {c: g[g["CG_DTYPE"] == "C"].set_index("date")["value"].dropna().sort_index() for c, g in gap.groupby("BORROWERS_CTY")}

    # Early-warning test: was each crisis preceded by a gap above 10 points within the previous 3 years?
    rows, caught, total = [], 0, 0
    alarms, false_alarms = 0, 0
    for c, g in gaps.items():
        for yr in BANKING_CRISES.get(c, []):
            t = pd.Timestamp(yr, 7, 1)
            w = g[(g.index > t - pd.DateOffset(years=3)) & (g.index <= t)]
            if w.empty:
                rows.append([NAMES[c], yr, "–", P.pill("no data", "none")])
                continue
            total += 1
            hit = w.max() > 10
            caught += hit
            rows.append([NAMES[c], yr, round(float(w.max()), 1), P.pill("warned" if hit else "missed", "good" if hit else "bad")])
        # Alarm episodes: first quarter of each run above 10.
        above = g > 10
        starts = g.index[above & ~above.shift(1, fill_value=False)]
        for s in starts:
            if s > g.index[-1] - pd.DateOffset(years=3):
                continue  # too recent to judge
            alarms += 1
            crisis = any(s <= pd.Timestamp(y, 7, 1) <= s + pd.DateOffset(years=4) for y in BANKING_CRISES.get(c, []))
            false_alarms += not crisis

    us = ratio["US"]
    res = spectral_test(np.log(us.values), "rw", n_sur=800, min_period=6, seed=31)  # quarters
    fin = band_strength(res, 15 * 4, 20 * 4)

    latest = {c: (g.index[-1], float(g.iloc[-1])) for c, g in gaps.items()}
    panels = [
        P.chart("Private credit as % of GDP", "Total credit to households and companies (BIS). Long climbs end in busts: Japan 1990, the US and UK in 2008. China's climb is the largest on record.",
                [P.series_line(ratio[c], NAMES[c], COLORS[c]) for c in ["US", "JP", "GB", "CN", "IN"] if c in ratio],
                {"yaxis": {"title": {"text": "% of GDP"}}}, P.recessions("1947-01-01"), wide=True),
        P.chart("Credit gap: credit/GDP above its trend", "BIS credit-to-GDP gap. Above +10 points (dashed) is the Basel early-warning level. Dotted lines: banking crises.",
                [P.series_line(g, NAMES[c], COLORS[c]) for c, g in gaps.items()],
                {"yaxis": {"title": {"text": "points above trend"}}},
                [P.hline(10, "--bad", "dash"), P.hline(0, "--line", "solid")] +
                [P.vline(f"{y}-07-01", COLORS[c], "dot") for c, ys_ in BANKING_CRISES.items() for y in ys_ if c in gaps]),
        P.table("Did the credit gap warn before crises?", "A crisis counts as 'warned' if the gap topped +10 within the 3 years before it.",
                ["Country", "Crisis", "Max gap before", "Result"], rows),
        P.spectrum_panel(res, "US credit/GDP: is there a financial cycle?",
                         "Spectrum of US log credit/GDP vs random walks. Shaded: the 15–20 year 'financial cycle' found by BIS researchers (Borio). 78 years of data allows ~4 repeats.",
                         scale=4, unit="years", bands=[(15, 20, "Financial cycle")]),
        P.tiles("Where things stand now", "Latest BIS credit gap readings (points above trend).",
                [{"value": f"{v:+.1f}", "label": f"{NAMES[c]} · {d:%b %Y}", "tone": "bad" if v > 10 else ("good" if v < 0 else None)}
                 for c, (d, v) in latest.items()]),
    ]
    rate = caught / total if total else float("nan")
    status = "supported" if rate >= 0.6 and fin > 1 else ("mixed" if rate >= 0.5 or fin > 1 else "not supported")
    fin_txt = ("clears the strict bar" if fin > res["family"] else "beats the loose band only" if fin > 1 else "does not beat noise")
    warn_txt = ("a useful warning sign" if total and rate >= 0.5 else "a noisy warning sign on its own")
    head = (f"The 15–20 year financial cycle in US credit/GDP {fin_txt} (strength {fin:.2f} vs strict bar {res['family']:.2f}). "
            f"But the credit gap topped +10 before only <b>{caught} of {total}</b> banking crises tested, and {false_alarms} of {alarms} alarm episodes "
            f"had no crisis within 4 years (the 2020 GDP collapse also inflated every gap), so it is {warn_txt}.")
    return {"id": "a3", "num": 3, "title": "Credit and debt cycles", "question": "Do debt booms build and bust in a repeating pattern?",
            "status": status, "headline": head,
            "sources": "BIS total credit and credit-to-GDP gap statistics; Laeven & Valencia banking crisis dates; NBER recessions.",
            "panels": panels}
