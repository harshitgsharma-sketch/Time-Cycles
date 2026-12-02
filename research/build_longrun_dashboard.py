"""Build the standalone Nifty Long Run dashboard (nifty-long-run/data.js) from research/out/multi_year.json.

    .venv/bin/python research/multi_year.py
    .venv/bin/python research/build_longrun_dashboard.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "research" / "out" / "multi_year.json").read_text())
OUT = ROOT / "nifty-long-run"
SIG = {s["id"]: s for s in R["signals"]}
C = R["charts"]
COMP = R["composite"]
LABELS = {"holds": "Holds up", "era": "One era only", "near": "Near miss", "hint": "Weak hint", "no": "No pattern",
          "trap": "Looks strong, isn't"}
TRAPS = ("ten_year", "trend_dev", "drawdown")
fp = lambda p: "—" if p is None else (f"{p:.3f}" if p < 0.01 else f"{p:.2f}")
STATE = {1: "Green", 0: "Neutral", -1: "Red", None: "—"}


def fmt_val(s):
    v = s["now"]["value"]
    k = s["id"]
    if k in ("pb", "pe", "cape5"):
        return f"{v:.2f}"
    if k == "dy":
        return f"{v:.2f}%"
    if k in ("trend_dev", "drawdown", "breakout", "mom12", "ten_year", "decade_echo", "halves", "eps_growth", "night_day"):
        return f"{v * 100:+.1f}%"
    if k == "vol12":
        return f"{v * 100:.1f}%"
    if k == "twins":
        return f"{v * 100:+.0f}% (5-yr)"
    if k == "election":
        return f"{v:.0f} months"
    return f"{v:.2f}"


def verdict(s):
    return "trap" if s["id"] in TRAPS else s["verdict"]


def state_runs(states):
    """Merge consecutive months with the same state into shaded bands."""
    shapes = []
    d = C["dates"]
    i = 0
    while i < len(states):
        st = states[i]
        j = i
        while j + 1 < len(states) and states[j + 1] == st:
            j += 1
        if st in (1, -1):
            shapes.append({"type": "rect", "xref": "x", "yref": "paper", "x0": d[i] + "-01", "x1": d[min(j + 1, len(d) - 1)] + "-01",
                           "y0": 0, "y1": 1, "line": {"width": 0}, "layer": "below",
                           "fillcolor": "--pos@0.16" if st == 1 else "--neg@0.12"})
        i = j + 1
    return shapes


def comp_states():
    out = []
    for _, g in COMP["series"]:
        out.append(None if g is None else (1 if g >= 0.7 else (-1 if g <= 0.3 else 0)))
    return out


def timeline_card():
    st = comp_states()
    dates = [d + "-15" for d in C["dates"]]
    return {"kind": "chart", "wide": True, "verdict": "holds", "height": 380,
            "title": "The valuation gate, month by month (no hindsight)",
            "help": "Nifty 50 (log scale). Each month the dividend yield and P/B are ranked against their own history up to that month only, "
                    "with the direction learned only from 5-year outcomes already known by then. Green = the cheapest 30% so far, red = the most expensive 30%. "
                    "The dashed line is the yearly return the next 5 years actually delivered from each month (right axis).",
            "traces": [{"type": "scatter", "mode": "lines", "x": dates, "y": C["level"], "name": "Nifty 50", "line": {"color": "--ink", "width": 1.6},
                        "hovertemplate": "%{x|%b %Y}: %{y:,.0f}<extra></extra>"},
                       {"type": "scatter", "mode": "lines", "x": dates, "y": C["f60"], "name": "Next 5 years, % a year", "yaxis": "y2",
                        "line": {"color": "--s1", "width": 1.3, "dash": "dot"}, "connectgaps": False,
                        "hovertemplate": "start %{x|%b %Y}: next 5 yrs %{y:+.1f}% a year<extra></extra>"}],
            "layout": {"shapes": state_runs(st), "yaxis": {"type": "log", "title": {"text": "Nifty 50"}, "tickvals": [1000, 2000, 5000, 10000, 20000, 30000],
                                 "ticktext": ["1,000", "2,000", "5,000", "10,000", "20,000", "30,000"]},
                       "yaxis2": {"overlaying": "y", "side": "right", "ticksuffix": "%", "showgrid": False, "zeroline": True, "range": [-10, 45]},
                       "xaxis": {"range": ["1999-01-01", C["dates"][-1] + "-28"]}, "margin": {"r": 50}}}


def rule_rows(rule, name):
    rows = []
    for lab, key in (("Green (cheap)", "green"), ("Neutral", "neutral"), ("Red (expensive)", "red"), ("Every month", "all")):
        cells = [name, lab]
        for h in ("36", "60"):
            r = rule[h].get(key)
            cells += ["—"] * 4 if r is None else [r["n"], f"{r['median_ann']:+.1f}%", f"{r['up'] * 100:.0f}%", f"{r['worst_ann']:+.1f}%"]
        rows.append(cells)
    return rows


def rule_table():
    rows = rule_rows(COMP["rule"], "Gate (yield + P/B)") + rule_rows(SIG["dy"]["rule"], "Dividend yield") + rule_rows(SIG["pb"]["rule"], "P/B")
    return {"kind": "table", "wide": True, "verdict": "holds", "title": "What each state of the gate went on to deliver",
            "help": "Month-end starts from Jan 2000 that have a full 3- or 5-year outcome (to Nov 2026). Months = how many starts fell in that state; "
                    "these overlap heavily, and the green months with a known outcome come from about six cheap spells (late 2008–early 2009, 2011–12, 2013, early 2014, early 2016, Mar–Jun 2020). "
                    "The gate needs 5 years of history before it can rank anything, so it is silent before 2004. "
                    "Returns are price only, so add roughly 1–1.5% a year for dividends.",
            "columns": ["Signal", "State", "3 yrs: months", "median a year", "ended up", "worst a year", "5 yrs: months", "median a year", "ended up", "worst a year"],
            "rows": rows}


def scatter_card(k, title, help_, xfmt):
    s = SIG[k]
    xs, ys, txt = [], [], []
    for d, v, f in zip(C["dates"], s["series"], C["f60"]):
        if v is not None and f is not None:
            xs.append(v); ys.append(f); txt.append(d)
    return {"kind": "chart", "verdict": "holds", "title": title, "help": help_, "height": 320,
            "traces": [{"type": "scatter", "mode": "markers", "x": xs, "y": ys, "text": txt,
                        "marker": {"color": [int(t[:4]) for t in txt], "colorscale": [[0, "--s2"], [1, "--s1"]], "size": 6, "opacity": 0.8,
                                   "showscale": False},
                        "hovertemplate": "%{text}: " + xfmt + " → next 5 yrs %{y:+.1f}% a year<extra></extra>"},
                       ],
            "layout": {"showlegend": False, "xaxis": {"title": {"text": s["name"]}}, "yaxis": {"ticksuffix": "%", "title": {"text": "next 5 years, % a year"}},
                       "shapes": [{"type": "line", "x0": s["now"]["value"], "x1": s["now"]["value"], "yref": "paper", "y0": 0, "y1": 1,
                                   "line": {"color": "--brand", "dash": "dash", "width": 1.5}}],
                       "annotations": [{"x": s["now"]["value"], "yref": "paper", "y": 1, "text": f"now ({s['now']['date']})", "showarrow": False,
                                        "yanchor": "bottom", "font": {"color": "--brand", "size": 11}}]}}


def leaderboard():
    rows = sorted(R["signals"], key=lambda s: abs(s["score"]))
    col = {"holds": "--holds", "near": "--near", "hint": "--near", "era": "--near", "trap": "--neg", "no": "--no"}
    return {"kind": "chart", "wide": True, "height": 760, "title": "Every idea, scored on the next 3–5 years",
            "help": "Bar = rank correlation between the signal and the next 3- and 5-year return (average of the two; negative means a high reading came before weak years). "
                    "Diamond = what the same calculation gives on 500 random price paths with no multi-year memory. A bar is only worth something if it sits well away from its diamond: "
                    "the red bars look strong, but random paths produce much of the same effect (overlapping windows and a trending index make mean reversion appear out of nothing). "
                    "Signals without a diamond aren't built from price; they were tested against shuffled versions of themselves.",
            "traces": [{"type": "bar", "orientation": "h", "y": [s["name"] for s in rows], "x": [s["score"] for s in rows],
                        "marker": {"color": [col[verdict(s)] for s in rows]},
                        "customdata": [[s["family"], fp(s["p"]), LABELS[verdict(s)]] for s in rows],
                        "hovertemplate": "%{y} (%{customdata[0]})<br>score %{x:+.2f}, p = %{customdata[1]}<br>%{customdata[2]}<extra></extra>"},
                       {"type": "scatter", "mode": "markers", "y": [s["name"] for s in rows], "x": [s["null_centre"] for s in rows],
                        "marker": {"symbol": "diamond", "size": 9, "color": "--ink"}, "name": "random paths",
                        "hovertemplate": "random paths give %{x:+.2f}<extra></extra>"}],
            "layout": {"showlegend": False, "margin": {"l": 220}, "xaxis": {"range": [-0.75, 0.75], "title": {"text": "3–5 year score (rank correlation)"}},
                       "yaxis": {"tickfont": {"size": 11.5}}}}


def trap_card():
    rows = [[SIG[k]["name"], f"{SIG[k]['score']:+.2f}", f"{SIG[k]['null_centre']:+.2f}", fp(SIG[k]["p"]),
             f"{SIG[k]['quintiles'][0]['ann60']:+.1f}% / {SIG[k]['quintiles'][-1]['ann60']:+.1f}%"] for k in TRAPS]
    return {"kind": "table", "verdict": "trap", "title": "\"It fell a lot, so it will bounce\" is mostly arithmetic",
            "help": "These look like the strongest multi-year signals: the 10-year return correlates −0.62 with the next 3–5 years. "
                    "But random price paths with no memory at all already give −0.29, because overlapping windows share the same years and a trending index "
                    "drifts back toward its own average. What's left over is within chance. Buying after a big drawdown did well (2003, 2009, 2020), but that is 3–5 episodes.",
            "columns": ["Signal", "Real score", "Random paths", "p", "Next 5 yrs: lowest / highest fifth"], "rows": rows}


def now_table():
    order = ["dy", "pb", "pe", "cape5", "skew12", "mom12", "trend_dev", "drawdown", "ten_year", "vol12", "twins", "cycle_proj"]
    rows = []
    for k in order:
        s = SIG[k]
        rows.append([s["name"], LABELS[verdict(s)], fmt_val(s), f"{s['now']['pct'] * 100:.0f}th", STATE[s["now"]["state"]]])
    rows.insert(0, ["Gate (yield + P/B)", "Holds up", f"score {COMP['now']:.2f}", f"{COMP['now'] * 100:.0f}% favourable",
                    STATE[1 if COMP["now"] >= 0.7 else (-1 if COMP["now"] <= 0.3 else 0)]])
    return {"kind": "table", "wide": True, "title": f"Where things stand ({SIG['pb']['now']['date']})",
            "help": "Percentile = where today's reading sits in the signal's own history. State = the walk-forward rule (most favourable 30% green, least favourable 30% red), "
                    "with direction learned from past outcomes. Only the first three rows have earned any weight; the rest are shown so you can see what they would say.",
            "columns": ["Signal", "Verdict", "Now", "Percentile", "State"], "rows": rows}


def era_card():
    rows = []
    for k in ("dy", "pb", "pe", "cape5"):
        s = SIG[k]
        rows.append([s["name"], f"{s['score']:+.2f}", f"{s['era1']:+.2f}", f"{s['era2']:+.2f}", fp(s["p"]), fp(s["p_adj"]), LABELS[verdict(s)]])
    split = SIG["pb"]["era_split"]
    return {"kind": "table", "verdict": "near", "title": "Valuation still works, but less than it used to",
            "help": f"Score in each half of the start dates (split at {split}). Dividend yield and P/B keep the same sign in both halves but are weaker in the second, "
                    "as index P/B has drifted up with more banks, tech and consumer names in the Nifty. P/E and CAPE-5 lose it in the second half. "
                    "Valuation data starts in 1999, so a 5-year view has under 5 separate periods.",
            "columns": ["Signal", "Score", "First half", "Second half", "p", "p (corrected)", "Verdict"], "rows": rows}


def all_table():
    rows = []
    for s in sorted([s for s in R["signals"] if not s["family"].startswith("Valuation")], key=lambda s: s["p"]):
        rows.append([s["family"], s["name"], s["from"], f"{s['rho36']:+.2f}", f"{s['rho60']:+.2f}",
                     "—" if s["null_centre"] is None else f"{s['null_centre']:+.2f}", fp(s["p"]), fp(s["p_adj"]),
                     "—" if s["era1"] is None else f"{s['era1']:+.2f} / {s['era2']:+.2f}", LABELS[verdict(s)]])
    return {"kind": "table", "wide": True, "title": "All 24 wild signals",
            "help": "3 yrs / 5 yrs = rank correlation with the next 3- and 5-year return. Random = the same on random paths (price signals). "
                    "p is against random paths (price signals) or shuffled-rhythm copies (the rest); corrected = Holm across all 24. Eras = score in each half of the start dates.",
            "columns": ["Direction", "Signal", "From", "3 yrs", "5 yrs", "Random", "p", "corrected", "Eras", "Verdict"], "rows": rows}


def desc_table():
    rows = [[s["family"], s["name"], s["desc"]] for s in R["signals"] if not s["family"].startswith("Valuation")]
    return {"kind": "table", "wide": True, "title": "What each signal measures",
            "help": "Every signal uses only data available at that month end.", "columns": ["Direction", "Signal", "Measures"], "rows": rows,
            "wrap": True}


def hint_cards():
    out = []
    for k, title, txt in (
            ("skew12", "A year of crash days came before better years (weak hint)",
             "When last year's biggest days were mostly down (negative skew), the next 3–5 years were a little better: lowest fifth +13.7% a year vs +9.6% for the highest. "
             "p = {p} against random paths, and it fades in the second half of the history."),
            ("mom12", "A weak last 12 months came before better years (no pattern after the random-path check)",
             "Lowest fifth of 12-month returns: +13.1% a year over the next 5; highest fifth: +7.0%. Random paths already produce a quarter of this, leaving p = {p}.")):
        s = SIG[k]
        q = s["quintiles"]
        out.append({"kind": "chart", "verdict": verdict(s) if k != "mom12" else "no", "title": title, "help": txt.format(p=fp(s["p"])), "height": 260,
                    "traces": [{"type": "bar", "x": ["Lowest fifth", "2nd", "3rd", "4th", "Highest fifth"], "y": [r["ann60"] for r in q],
                                "marker": {"color": "--s1@0.7"}, "text": [f"{r['ann60']:+.1f}%" for r in q], "textposition": "outside", "cliponaxis": False,
                                "hovertemplate": "%{x}: next 5 yrs %{y:+.1f}% a year<extra></extra>"}],
                    "layout": {"showlegend": False, "yaxis": {"ticksuffix": "%", "range": [0, 20], "title": {"text": "next 5 yrs, % a year"}},
                               "xaxis": {"title": {"text": s["name"]}}}})
    return out


def echo_card():
    e = R["fractal_echo"]
    rows = [[f"Last {L} months → next {5 * int(L)} months", f"{e[L]['obs']:+.3f}", f"{e[L]['null_centre']:+.3f}", fp(e[L]["p"])] for L in ("12", "6")]
    return {"kind": "table", "verdict": "no", "title": "Fractal echo: shapes don't repeat at 5× scale",
            "help": "Average correlation between the shape of the last 12 (6) months and the shape of the next 60 (30) months. Random paths give about the same, "
                    "because any trending series looks a bit like itself at every scale.",
            "columns": ["Test", "Real", "Random paths", "p"], "rows": rows}


def main():
    comp = COMP["rule"]
    g3, g5, r3 = comp["36"]["green"], comp["60"]["green"], comp["36"]["red"]
    now_g = COMP["now"]
    summary = [
        {"v": "holds", "t": "Only valuation works at 3–5 years",
         "d": f"Dividend yield and P/B are the only signals that pass correction and keep their sign in both halves. A high yield or low P/B came before "
             f"better 3–5 years (yield scores {SIG['dy']['score']:+.2f}, P/B {SIG['pb']['score']:+.2f})."},
        {"v": "holds", "t": "The setup: a valuation gate",
         "d": f"Walk-forward, no hindsight. Green (cheapest 30% so far): next 3 yrs median {g3['median_ann']:+.1f}% a year, every start up, worst {g3['worst_ann']:+.1f}% a year. "
             f"Red: {r3['median_ann']:+.1f}% a year and {100 - r3['up'] * 100:.0f}% of starts lost money over 3 yrs. Neutral ≈ the long-run 11%."},
        {"v": "near", "t": f"Today: neutral, leaning cheap ({now_g * 100:.0f}% favourable)",
         "d": f"P/B {SIG['pb']['now']['value']:.2f} is lower than {100 - SIG['pb']['now']['pct'] * 100:.0f}% of its history since 1999; dividend yield "
             f"{SIG['dy']['now']['value']:.2f}% is mid-range. The gate was green from May to Oct 2026; November's 11% rally moved it back to neutral."},
        {"v": "trap", "t": "\"Big fall, so big rise\" is mostly arithmetic",
         "d": "The 10-year return and the distance from the 5-year average look like strong reversal signals, but random paths with no memory produce half the effect. What's left is within chance."},
        {"v": "no", "t": "24 wild ideas, none survive",
         "d": "Pattern twins, sine cycles, market words, volatility regimes, crash days, fractal echo, overnight vs daytime, round numbers, visibility graphs, "
             "election cycle, Jupiter–Saturn, the 18.6-year node and sunspots: none passes correction."},
    ]
    visible = [timeline_card(), rule_table(), now_table(),
               scatter_card("dy", "Dividend yield vs the next 5 years", "Each dot is a month-end start (1999–2021, older = orange, newer = blue). Dashed line = today.", "%{x:.2f}%"),
               scatter_card("pb", "P/B vs the next 5 years", "Each dot is a month-end start (1999–2021, older = orange, newer = blue). Dashed line = today.", "P/B %{x:.2f}"),
               era_card(), trap_card(), leaderboard()]
    hidden = hint_cards() + [echo_card(), all_table(), desc_table()]
    data = {"labels": LABELS, "asof": R["asof"], "months": R["months"], "paths": R["paths"], "summary": summary, "visible": visible, "hidden": hidden}
    OUT.mkdir(exist_ok=True)
    (OUT / "data.js").write_text("window.NL = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("wrote", OUT / "data.js", (OUT / "data.js").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
