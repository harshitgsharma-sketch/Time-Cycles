"""Build the standalone Nifty Horizons dashboard (nifty-horizons/data.js) from research/out/broad_lens.json.

    .venv/bin/python research/broad_lens.py
    .venv/bin/python research/build_horizons_dashboard.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "research" / "out" / "broad_lens.json").read_text())
OUT = ROOT / "nifty-horizons"
ERAS = ["1990–2007", "2008–2026"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def holding_cards():
    H = R["holding"]
    labels = [h["label"] for h in H]
    odds = {"kind": "chart", "title": "The longer you hold, the better the odds",
            "help": "For every month-end start since 1990, the share that ended higher after each holding period. Short holds are close to a coin flip; "
                    "from 3 years on, nearly every start ended up. Price only: dividends add roughly 1–1.5% a year.",
            "height": 300,
            "traces": [{"type": "bar", "x": labels, "y": [round(h["up_share"] * 100, 1) for h in H],
                        "marker": {"color": ["--brand@0.45" if h["up_share"] < 0.8 else "--brand" for h in H]},
                        "text": [f"{h['up_share'] * 100:.0f}%" for h in H], "textposition": "outside", "cliponaxis": False,
                        "hovertemplate": "%{x}: %{y:.0f}% of starts ended up<extra></extra>"}],
            "layout": {"showlegend": False, "yaxis": {"ticksuffix": "%", "range": [0, 110], "title": {"text": "share of starts that ended up"}},
                       "shapes": [{"type": "line", "xref": "paper", "x0": 0, "x1": 1, "y0": 50, "y1": 50, "line": {"color": "--muted", "dash": "dash", "width": 1}}]}}
    spread = {"kind": "chart", "title": "…and the range of outcomes narrows",
              "help": "Yearly return over each holding period: the middle 80% of start dates (bar from the 10th to the 90th percentile) and the median (dot). "
                      "The median stays near 11–12% a year; what shrinks is the spread around it.",
              "height": 300,
              "traces": [{"type": "bar", "x": labels, "base": [h["p10_ann"] for h in H], "y": [round(h["p90_ann"] - h["p10_ann"], 1) for h in H],
                          "marker": {"color": "--s1@0.35"}, "name": "10th–90th percentile",
                          "customdata": [[h["p10_ann"], h["p90_ann"]] for h in H], "hovertemplate": "%{x}: %{customdata[0]:+.0f}% to %{customdata[1]:+.0f}% a year<extra></extra>"},
                         {"type": "scatter", "mode": "markers", "x": labels, "y": [h["median_ann"] for h in H], "name": "Median",
                          "marker": {"color": "--ink", "size": 9}, "hovertemplate": "%{x}: median %{y:+.1f}% a year<extra></extra>"}],
              "layout": {"yaxis": {"ticksuffix": "%", "title": {"text": "% a year"}, "range": [-70, 190]}, "legend": {"y": 1.16}}}
    table = {"kind": "table", "wide": True, "title": "Holding-period odds",
             "help": "Every month-end start since Jul 1990. 'Separate periods' is how many non-overlapping windows the history holds: the 10-year row rests on fewer than three.",
             "columns": ["Hold", "Ended up", "Median a year", "10th–90th pct a year", "Worst (total)", "Worst start", "Best (total)", "Separate periods"],
             "rows": [[h["label"], f"{h['up_share'] * 100:.0f}%", f"{h['median_ann']:+.1f}%", f"{h['p10_ann']:+.0f}% to {h['p90_ann']:+.0f}%",
                       f"{h['worst_total']:+.0f}%", h["worst_start"], f"{h['best_total']:+.0f}%", h["independent"]] for h in H]}
    return [odds, spread, table]


def after_run_card(a, title, verdict, extra):
    rows = a["rows"]
    xs = [f"{r['past_range'][0]:+.0f}% to {r['past_range'][1]:+.0f}%" for r in rows]
    tr = [{"type": "bar", "name": "All years", "x": xs, "y": [r["fwd_mean_ann"] for r in rows],
           "marker": {"color": ["--pos" if r["fwd_mean_ann"] >= 0 else "--neg" for r in rows]},
           "text": [f"{r['fwd_up_share'] * 100:.0f}% up" for r in rows], "textposition": "outside", "cliponaxis": False,
           "hovertemplate": "last %{x}<br>next: %{y:+.1f}% a year<extra></extra>"}]
    for e, col, end in zip(ERAS, ["--s1", "--s2"], ["bottom_fwd_ann", "top_fwd_ann"]):
        if e in a["eras"]:
            tr.append({"type": "scatter", "mode": "markers", "name": e, "x": [xs[0], xs[-1]], "y": [a["eras"][e]["bottom_fwd_ann"], a["eras"][e]["top_fwd_ann"]],
                       "marker": {"color": col, "size": 11, "symbol": "diamond"}})
    lk = "12 months" if a["look"] == 12 else "3 years"
    return {"kind": "chart", "wide": True, "verdict": verdict, "title": title,
            "help": f"Every month-end since 1990, grouped into fifths by the Nifty's return over the previous {lk}; bars show the average yearly return over the next {lk} "
                    f"(label: share that ended up). Diamonds: the lowest and highest fifth in each era. Best minus worst fifth: {a['top_minus_bottom_ann']:+.1f}% a year "
                    f"(p = {a['p']:.3f}; only about {a['independent_periods']:.0f} separate periods). " + extra +
                    f" Today the last {lk} returned {a['now_past']:+.1f}%, which falls in fifth {a['now_bucket']}.",
             "height": 320, "traces": tr,
             "layout": {"xaxis": {"title": {"text": f"return over the previous {lk} (log %)"}, "type": "category"},
                        "yaxis": {"ticksuffix": "%", "title": {"text": f"next {lk}, % a year"}}}}


def grid_card():
    g = R["lookback_horizon"]
    c = g["corner"]
    look = [f"last {L} mo" for L in g["look"]]
    hor = [f"next {H} mo" for H in g["hor"]]
    text = [[f"{v:+.2f}" if v is not None else "" for v in row] for row in g["corr"]]
    return {"kind": "heatmap", "wide": True, "verdict": "no", "title": "Does the recent past predict the next stretch? (lookback × horizon map)",
            "help": f"Correlation between the Nifty's return over the last 1–60 months (rows) and the next 1–36 months (columns), every month-end since 1990. "
                    f"Blue = what went up tended to keep going; red = it tended to give back. The red corner (long past vs long future) looks like mean reversion, "
                    f"but overlapping windows push these correlations below zero even in shuffled data. The corner averages {c['corr']:+.2f} against {c['null']:+.2f} "
                    f"for shuffled data (p = {c['p']:.2f}); the extra comes only from 2008–2026 ({c['eras']['2008–2026']['excess']:+.2f}), not 1990–2007 "
                    f"({c['eras']['1990–2007']['excess']:+.2f}). No cell passes after correction.",
            "z": g["corr"], "x": hor, "y": look, "text": text, "zmin": -0.5, "zmax": 0.5, "height": 360}


def rolling_card():
    ro = R["rolling"]
    return {"kind": "chart", "wide": True, "title": "Has it always been this way? (rolling 10 years)",
            "help": "Each point uses the 10 years ending there. Solid: correlation between one 12-month return and the next. Dotted: correlation between one month and the next. "
                    "The 12-month line has been below zero almost the whole time since 2000 (strong runs partly given back), apart from the window covering 2008. "
                    "The month-to-month line hovers near zero.",
            "height": 280,
            "traces": [{"type": "scatter", "mode": "lines", "name": "12 months vs next 12", "x": [r["end"] for r in ro], "y": [r["12m_vs_next_12m"] for r in ro],
                        "line": {"color": "--brand", "width": 2}},
                       {"type": "scatter", "mode": "lines", "name": "1 month vs next", "x": [r["end"] for r in ro], "y": [r["lag1_month"] for r in ro],
                        "line": {"color": "--muted", "width": 1.4, "dash": "dot"}}],
            "layout": {"yaxis": {"range": [-0.8, 0.5], "title": {"text": "correlation"}},
                       "shapes": [{"type": "line", "xref": "paper", "x0": 0, "x1": 1, "y0": 0, "y1": 0, "line": {"color": "--muted", "width": 1}}]}}


def correlogram_card(scale, unit, title):
    c = R["correlograms"][scale]
    best = min(range(len(c["lags"])), key=lambda i: c["p_point"][i])
    tr = [{"type": "bar", "name": "Correlation", "x": c["lags"], "y": c["acf"], "marker": {"color": ["--brand" if p < 0.05 else "--muted" for p in c["p_point"]]},
           "hovertemplate": f"{unit} %{{x}} later: %{{y:+.3f}}<extra></extra>"},
          {"type": "scatter", "mode": "lines", "name": "95% range for chance", "x": c["lags"], "y": c["band95"], "line": {"color": "--neg", "dash": "dash", "width": 1}},
          {"type": "scatter", "mode": "lines", "showlegend": False, "x": c["lags"], "y": [-b for b in c["band95"]], "line": {"color": "--neg", "dash": "dash", "width": 1}}]
    return {"kind": "chart", "verdict": "no", "title": title,
            "help": f"Correlation of each {unit} with the one 1…{c['lags'][-1]} {unit}s later ({c['n']} {unit}s). Dashed lines: the range chance gives at each lag. "
                    f"A few bars poke out, as expected with this many lags; the strongest ({unit} {c['lags'][best]}, {c['acf'][best]:+.3f}) has p = {c['p_family'][best]:.2f} "
                    f"once all lags are counted.",
            "height": 260, "traces": tr,
            "layout": {"xaxis": {"title": {"text": f"{unit}s later"}}, "yaxis": {"title": {"text": "correlation"}}, "legend": {"y": 1.2}}}


def month_matrix_card():
    mm = R["month_matrix"]
    top = mm["pairs"][0]
    return {"kind": "heatmap", "wide": True, "verdict": "no", "title": "Which months move together within a year?",
            "help": f"Correlation between each pair of calendar months across {mm['n_years']} years ({mm['years'][0]}–{mm['years'][1]}). Some pairs look striking "
                    f"(strongest: {top['a']} and {top['b']}, {top['corr']:+.2f}), but with 66 pairs and 35 years that is what chance produces: p = {top['p_family']:.2f} "
                    f"once every pair is counted.",
            "z": mm["matrix"], "x": MONTHS, "y": MONTHS, "text": [[f"{v:+.2f}" if i != j else "" for j, v in enumerate(row)] for i, row in enumerate(mm["matrix"])],
            "zmin": -0.6, "zmax": 0.6, "height": 400, "diag_blank": True}


def quarter_card():
    q = R["quarter_matrix"]
    return {"kind": "table", "verdict": "no", "title": "Which quarters move together within a year?",
            "help": f"Correlation between quarters of the same year across {q['n_years']} years, with p counting all six pairs together.",
            "columns": ["Pair", "Correlation", "p (all pairs)"], "rows": [[f"{p['a']} & {p['b']}", f"{p['corr']:+.2f}", f"{p['p_family']:.2f}"] for p in q["pairs"]]}


def halves_card():
    h = R["halves"]
    return {"kind": "chart", "verdict": "no", "title": "First half of the year vs second half",
            "help": f"Each dot is a year: January–June return across, July–December up. Correlation {h['h1_h2']['corr']:+.2f} (p = {h['h1_h2']['p']:.2f}). "
                    f"After an up first half the second half averaged {h['h1_h2']['h2_after_up_h1']:+.1f}%, after a down one {h['h1_h2']['h2_after_down_h1']:+.1f}%. "
                    f"Second half vs the next year's first half: {h['h2_next_h1']['corr']:+.2f} (p = {h['h2_next_h1']['p']:.2f}).",
            "height": 300,
            "traces": [{"type": "scatter", "mode": "markers+text", "x": [p[1] for p in h["pairs"]], "y": [p[2] for p in h["pairs"]], "text": [str(p[0])[2:] for p in h["pairs"]],
                        "textposition": "top center", "textfont": {"size": 9, "color": "--muted"}, "marker": {"color": "--brand", "size": 7},
                        "hovertemplate": "H1 %{x:.1f}% → H2 %{y:.1f}%<extra></extra>"}],
            "layout": {"showlegend": False, "xaxis": {"ticksuffix": "%", "title": {"text": "Jan–Jun"}}, "yaxis": {"ticksuffix": "%", "title": {"text": "Jul–Dec"}}}}


def main():
    a1, a3 = R["after_1y"], R["after_3y"]
    e1 = a1["eras"]
    a1_card = after_run_card(a1, "After a big 12 months, the next 12 have been weaker", "near",
                             f"The same in both eras (best minus worst fifth {e1['1990–2007']['spread']:+.0f}% in 1990–2007, {e1['2008–2026']['spread']:+.0f}% in 2008–2026), "
                             f"but with two such tests run it doesn't quite pass correction (adjusted p ≈ {min(1, a1['p'] * 2):.2f}). Probably the valuation effect seen through prices: "
                             f"big rallies leave the index dearer.")
    a3_card = after_run_card(a3, "After a big 3 years, the next 3?", "no", "Nothing beyond chance here.")
    visible = holding_cards() + [a1_card, grid_card(), rolling_card()]
    hidden = [correlogram_card("week", "week", "Week by week"), correlogram_card("month", "month", "Month by month"),
              correlogram_card("quarter", "quarter", "Quarter by quarter"), correlogram_card("year", "year", "Year by year"),
              month_matrix_card(), quarter_card(), halves_card(), a3_card]
    summary = [
        {"v": "holds", "t": "Time is the edge", "d": "Share of starts that ended up: 57% after a month, 70% after a year, 87% after 3 years, 94% after 5, 99% after 10. "
                                                   "Median ~11–12% a year at every horizon; only the spread narrows."},
        {"v": "near", "t": "Big 12-month rallies get partly given back",
         "d": f"After the best fifth of 12-month runs the next 12 months averaged {a1['rows'][-1]['fwd_mean_ann']:+.0f}% (up {a1['rows'][-1]['fwd_up_share'] * 100:.0f}% of the time); "
              f"after the worst fifth {a1['rows'][0]['fwd_mean_ann']:+.0f}% (up {a1['rows'][0]['fwd_up_share'] * 100:.0f}%). Both eras; just short of passing."},
        {"v": "no", "t": "No memory between weeks, months, quarters or years",
         "d": "No lag at any scale, no pair of months or quarters, and no first-half/second-half link passes once the many comparisons are counted. "
              "The apparent long-horizon reversal is mostly an artefact of overlapping windows."},
    ]
    data = {"data": R["data"], "counts": R["counts"], "summary": summary, "visible": visible, "hidden": hidden,
            "labels": {"holds": "Holds up", "near": "Consistent near miss", "no": "No pattern"}}
    OUT.mkdir(exist_ok=True)
    (OUT / "data.js").write_text("window.NH = " + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";\n")
    print(f"→ {OUT / 'data.js'} ({(OUT / 'data.js').stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
