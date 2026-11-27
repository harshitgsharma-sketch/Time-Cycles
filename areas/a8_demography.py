"""Area 8 · Demographic and generational cycles: Dent's spending wave, Strauss–Howe turnings."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import TURNINGS
from cycles.stats import bootstrap_corr, regularity_p

NAMES = {"USA": "United States", "JPN": "Japan", "CHN": "China", "IND": "India", "DEU": "Germany",
         "GBR": "United Kingdom", "FRA": "France", "KOR": "South Korea"}
COLORS = {"USA": "--accent", "JPN": "--accent-2", "CHN": "--c4", "IND": "--c5", "DEU": "--c3", "GBR": "--c6", "FRA": "--muted", "KOR": "--bad"}
INDEX = {"USA": "^GSPC", "JPN": "^N225", "DEU": "^GDAXI", "GBR": "^FTSE", "FRA": "^FCHI", "KOR": "^KS11", "IND": "^BSESN", "CHN": "000001.SS"}
TURN_COLOR = {"High": "--good", "Awakening": "--c3", "Unraveling": "--warn", "Crisis": "--bad"}
ALL = tuple(NAMES)


def build():
    m = S.worldbank("SP.POP.4549.MA", ALL)
    f = S.worldbank("SP.POP.4549.FE", ALL)
    tot = S.worldbank("SP.POP.TOTL", ALL)
    work = S.worldbank("SP.POP.1564.TO.ZS", ALL)
    cpi = S.worldbank("FP.CPI.TOTL", ALL)
    share = (m + f) / tot * 100

    # Real stock index (annual average ÷ CPI) per country.
    real = {}
    for c, sym in INDEX.items():
        try:
            px = S.yahoo_daily(sym, start="1960-01-01")
        except Exception:
            continue
        a = px.groupby(px.index.year).mean()
        if c in cpi.columns:
            a = (a / cpi[c].reindex(a.index)).dropna()
        real[c] = a

    # 5-year non-overlapping windows: change in 45–49 share vs annual real return.
    pts = []
    for c, px in real.items():
        for y0 in range(1965, 2020, 5):
            y1 = y0 + 5
            if all(y in share.index for y in (y0, y1)) and y0 in px.index and y1 in px.index and np.isfinite(share.loc[[y0, y1], c]).all():
                pts.append((c, y0, share.loc[y1, c] - share.loc[y0, c], ((px[y1] / px[y0]) ** 0.2 - 1) * 100))
    dx = np.array([p[2] for p in pts]); dy = np.array([p[3] for p in pts])
    r, lo, hi = bootstrap_corr(dx, dy)
    # Within-country version: remove each country's average (fixed effects).
    df = pd.DataFrame(pts, columns=["c", "y0", "dx", "dy"])
    dm = df.groupby("c")[["dx", "dy"]].transform(lambda s: s - s.mean())
    r_fe, lo_fe, hi_fe = bootstrap_corr(dm["dx"].values, dm["dy"].values, seed=10)

    nikkei = real.get("JPN")
    peak_work = {c: (int(work[c].idxmax()), float(work[c].max())) for c in ["USA", "JPN", "CHN", "IND"] if c in work}
    crises = [a for k, a, b, _ in TURNINGS if k == "Crisis"]
    crisis_gaps = np.diff(crises)
    t_cv, t_p = regularity_p(crises)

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
                [P.series_line(share[c].dropna(), NAMES[c], COLORS[c]) for c in NAMES if c in share],
                {"yaxis": {"title": {"text": "% of population"}}}, wide=True),
        P.chart("Japan: peak spenders vs real Nikkei", "Annual average Nikkei 225 deflated by Japan's CPI (log, right) against Japan's 45–49 share (left).",
                [P.series_line(share["JPN"].dropna(), "Japan 45–49 share", "--accent-2"),
                 P.line(P.xs(nikkei.index), P.ys(nikkei.values / nikkei.iloc[0] * 100, 1), "Real Nikkei (start = 100)", "--ink", 1.3, axis="y2")] if nikkei is not None else [],
                {"yaxis": {"title": {"text": "% aged 45–49"}}, "yaxis2": {"type": "log", "title": {"text": "real index"}}}),
        P.chart("Does the spending wave predict stocks? (8 countries)",
                f"Each dot is one country over 5 years: change in the 45–49 share vs annual real stock return. {len(pts)} non-overlapping points. "
                f"Correlation {r:.2f} (95% interval {lo:.2f} to {hi:.2f}); within countries only: {r_fe:.2f} ({lo_fe:.2f} to {hi_fe:.2f}).",
                [{"type": "scatter", "mode": "markers", "x": [round(p[2], 2) for p in pts], "y": [round(p[3], 1) for p in pts],
                  "text": [f"{NAMES[p[0]]} {p[1]}–{p[1] + 5}" for p in pts], "hovertemplate": "%{text}<br>Δshare %{x}<br>real return %{y}%/yr<extra></extra>",
                  "marker": {"size": 8, "color": [COLORS[p[0]] for p in pts]}, "name": "Country × 5 years"}],
                {"xaxis": {"title": {"text": "change in 45–49 share (pts)"}}, "yaxis": {"title": {"text": "real return %/yr"}}, "showlegend": False}),
        P.chart("Working-age share (15–64)", "The 'demographic dividend' rises while this climbs. Peaks: " +
                ", ".join(f"{NAMES[c]} {y}" for c, (y, _) in peak_work.items()) + (" (India still rising)" if peak_work.get("IND", (0,))[0] >= 2023 else ""),
                [P.series_line(work[c].dropna(), NAMES[c], COLORS[c]) for c in ["USA", "JPN", "CHN", "IND"]],
                {"yaxis": {"title": {"text": "% of population"}}}),
        P.chart("Strauss–Howe generational turnings", f"The four 'turnings' of the Anglo-American saeculum as dated by the theory's authors. Crisis starts "
                f"{', '.join(map(str, crises))}: gaps of {', '.join(map(str, crisis_gaps))} years. More even than random dates? p = {t_p:.2f} (only 4 events). "
                "Hover a block for its era. The dates were chosen after the fact, so this cannot be a real test.",
                gantt, {"barmode": "stack", "xaxis": {"title": {"text": "year"}}, "yaxis": {"showticklabels": False}}, wide=True, height=200),
    ]
    strong = lo > 0 and lo_fe > 0
    link = "goes with better real stock returns" if strong else "shows only a weak, uncertain link to real stock returns"
    head = (f"Across 8 countries and {len(pts)} five-year periods, a rising share of 45–49-year-olds {link}: correlation "
            f"<b>{r:.2f}</b> ({lo:.2f} to {hi:.2f}), within countries {r_fe:.2f} ({lo_fe:.2f} to {hi_fe:.2f}). "
            + ("Both intervals exclude zero, so the link is real, though modest and slow-moving. " if strong else
               "The 95% interval includes zero, so the striking Japan 1990 story doesn't generalise. ")
            + "Generational turnings remain a narrative: their dates were set after the events.")
    for p_, r_ in zip(panels, ["support", "support", "key", "support", "support"]):
        P.role(p_, r_)
    claims = [
        P.claim("a8-spending", "A rising share of 45–49-year-olds lifts stock markets (Dent)", "A weak, uncertain link: Japan's 1990 story doesn't generalise."
                if not strong else "A modest real link.", f"Correlation {r:.2f} (95% interval {lo:.2f} to {hi:.2f}) across 8 countries, {len(pts)} five-year periods.",
                "mixed" if strong else ("not supported" if lo <= 0 else "mixed"), panels[2]["title"], None, "Global",
                {"kind": "corr", "value": r, "lo": lo, "hi": hi}),
        P.claim("a8-turnings", "Generational 'turnings' repeat every 80–90 years (Strauss–Howe)", "Can't be tested: the dates were chosen after the events.",
                f"Crisis starts {', '.join(map(str, crises))}.", "descriptive", panels[4]["title"], (80, 90), "US"),
    ]
    now_items = []
    if "IND" in work:
        w_in = work["IND"].dropna()
        now_items.append(P.now_item("India working-age share (15–64)", f"{w_in.iloc[-1]:.1f}%",
                                    f"{w_in.index[-1]}; {'still rising' if w_in.iloc[-1] >= w_in.iloc[-5:].max() else 'past its peak'}. Slow-moving tailwind for growth, not a market timer.",
                                    "high", "India"))
    takeaway = "Population ageing is slow and predictable, but it doesn't reliably time stock markets; generational 'turnings' can't be tested."
    evidence = f"Spending-wave correlation {r:.2f} (95% interval {lo:.2f} to {hi:.2f}) across 8 countries."
    return {"id": "a8", "num": 8, "title": "Demographic and generational cycles", "question": "Do population waves and generations set the rhythm of markets and politics?",
            "status": "mixed" if strong else "descriptive", "headline": head,
            "sources": "World Bank population by age and CPI (1960–2024); stock indices via Yahoo Finance (8 countries); Strauss & Howe, 'The Fourth Turning' (1997).",
            "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": claims, "now": now_items}
