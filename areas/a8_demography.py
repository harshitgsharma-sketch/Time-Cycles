"""Area 8 · Demographic and generational cycles: Dent's spending wave, Strauss–Howe turnings."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import TURNINGS

NAMES = {"USA": "United States", "JPN": "Japan", "CHN": "China", "IND": "India"}
COLORS = {"USA": "--accent", "JPN": "--accent-2", "CHN": "--c4", "IND": "--c5"}
TURN_COLOR = {"High": "--good", "Awakening": "--c3", "Unraveling": "--warn", "Crisis": "--bad"}


def build():
    m = S.worldbank("SP.POP.4549.MA")
    f = S.worldbank("SP.POP.4549.FE")
    tot = S.worldbank("SP.POP.TOTL")
    work = S.worldbank("SP.POP.1564.TO.ZS")
    share = (m + f) / tot * 100

    # Japan and US: peak-spender share vs stock prices (annual averages).
    nikkei = S.yahoo_daily("^N225", start="1965-01-01").groupby(lambda d: d.year).mean()
    us_real = S.shiller_monthly()["real_price"].groupby(lambda d: d.year).mean()

    # Decade-by-decade test: change in 45–49 share vs annualised real stock return (non-overlapping).
    pts = []
    for code, px in (("USA", us_real), ("JPN", nikkei)):
        for y0 in range(1965, 2015, 10):
            y1 = y0 + 10
            if y0 in share.index and y1 in share.index and y0 in px.index and y1 in px.index:
                pts.append((code, y0, share.loc[y1, code] - share.loc[y0, code], ((px[y1] / px[y0]) ** 0.1 - 1) * 100))
    corr = float(np.corrcoef([p[2] for p in pts], [p[3] for p in pts])[0, 1]) if len(pts) > 3 else float("nan")

    peak_work = {c: (int(work[c].idxmax()), float(work[c].max())) for c in work.columns}
    crises = [a for k, a, b, _ in TURNINGS if k == "Crisis"]
    crisis_gaps = np.diff(crises)

    gantt = []
    for kind in ["High", "Awakening", "Unraveling", "Crisis"]:
        rows = [t for t in TURNINGS if t[0] == kind]
        gantt.append({"type": "bar", "orientation": "h", "name": kind, "y": ["Turnings"] * len(rows),
                      "base": [a for _, a, _, _ in rows], "x": [b - a for _, a, b, _ in rows],
                      "marker": {"color": TURN_COLOR[kind], "line": {"color": "--card", "width": 1}},
                      "customdata": [[lab, a, b] for _, a, b, lab in rows], "textposition": "none",
                      "hovertemplate": "%{customdata[0]}<br>%{customdata[1]}–%{customdata[2]}<extra>" + kind + "</extra>"})

    panels = [
        P.chart("Peak spenders: people aged 45–49 as % of population", "Harry Dent's 'spending wave' idea: household spending peaks in the late 40s. "
                "Japan's share peaked around 1990, the year its bubble burst.",
                [P.series_line(share[c].dropna(), NAMES[c], COLORS[c]) for c in ["USA", "JPN", "CHN", "IND"]],
                {"yaxis": {"title": {"text": "% of population"}}}),
        P.chart("Japan: peak spenders vs the Nikkei", "Annual average Nikkei 225 (log, right) against Japan's 45–49 share (left).",
                [P.series_line(share["JPN"].dropna(), "Japan 45–49 share", "--accent-2"),
                 P.line(P.xs(nikkei.index), P.ys(nikkei.values, 0), "Nikkei 225", "--ink", 1.3, axis="y2")],
                {"yaxis": {"title": {"text": "% aged 45–49"}}, "yaxis2": {"type": "log", "title": {"text": "Nikkei"}}}),
        P.chart("Working-age share (15–64)", "The 'demographic dividend' rises while this climbs. Peaks: " +
                ", ".join(f"{NAMES[c]} {y}" for c, (y, _) in peak_work.items()) + (" (India still rising)" if peak_work.get("IND", (0,))[0] >= 2023 else ""),
                [P.series_line(work[c].dropna(), NAMES[c], COLORS[c]) for c in ["USA", "JPN", "CHN", "IND"]],
                {"yaxis": {"title": {"text": "% of population"}}}),
        P.chart("Does the spending wave predict stocks?", f"Each dot is one decade in the US or Japan: change in the 45–49 share vs the annual real stock return. "
                f"Correlation {corr:.2f} from only {len(pts)} points — suggestive at best.",
                [{"type": "scatter", "mode": "markers+text", "x": [round(p[2], 2) for p in pts], "y": [round(p[3], 1) for p in pts],
                  "text": [f"{'US' if p[0] == 'USA' else 'JP'} {p[1]}s" for p in pts], "textposition": "top center", "textfont": {"size": 10, "color": "--muted"},
                  "marker": {"size": 9, "color": [COLORS[p[0]] for p in pts]}, "name": "Decades"}],
                {"xaxis": {"title": {"text": "change in 45–49 share (pts)"}}, "yaxis": {"title": {"text": "real return %/yr"}}, "showlegend": False}),
        P.chart("Strauss–Howe generational turnings", f"The four 'turnings' of the Anglo-American saeculum as dated by the theory's authors. Crisis starts are "
                f"{', '.join(map(str, crises))}: gaps of {', '.join(map(str, crisis_gaps))} years. Hover a block for its era. The dates were chosen after the fact, so this cannot be tested — only read.",
                gantt, {"barmode": "stack", "xaxis": {"title": {"text": "year"}}, "yaxis": {"showticklabels": False}}, wide=True, height=200),
    ]
    head = (f"Demographics move slowly and predictably, which makes them useful context. Japan's peak-spender share topped out near its 1990 bubble, "
            f"and decade-level changes correlate {corr:.2f} with real stock returns, but from only {len(pts)} data points. "
            "Generational turnings are a narrative framework: their dates were set after the events, so they can't be tested.")
    return {"id": "a8", "num": 8, "title": "Demographic and generational cycles", "question": "Do population waves and generations set the rhythm of markets and politics?",
            "status": "descriptive", "headline": head,
            "sources": "World Bank population by age (1960–2024); Nikkei 225 via Yahoo Finance; Shiller real S&P prices; Strauss & Howe, 'The Fourth Turning' (1997).",
            "panels": panels}
