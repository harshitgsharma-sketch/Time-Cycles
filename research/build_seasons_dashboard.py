"""Build the standalone Seasons & Turns dashboard (seasons-turns/data.js).

    .venv/bin/python research/seasons_turns.py
    .venv/bin/python research/march_oos.py
    .venv/bin/python research/expiry_window.py
    .venv/bin/python research/build_seasons_dashboard.py
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "research" / "out" / "seasons_turns.json").read_text())
O = json.loads((ROOT / "research" / "out" / "march_oos.json").read_text())
OUT = ROOT / "seasons-turns"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SHORT = {"NIFTY": "Nifty 50", "CASTROLIND.NS": "Castrol", "GULFOILLUB.NS": "Gulf Oil", "SYMPHONY.NS": "Symphony", "ARE&M.NS": "Amara Raja", "DCBBANK.NS": "DCB Bank"}
fp = lambda p: f"{p:.3f}" if p < 0.01 else f"{p:.2f}"
LABELS = {"holds": "Holds up", "era": "One era only", "episodic": "Episodic, not yearly", "hint": "Weak hint", "no": "No pattern"}


def test(r, name):
    return next(t for t in r["tests"] if t["name"] == name)


def profile_chart(r, key, names, title, help_, height=280):
    rows = r[key]["rows"]
    pers = r[key]["persistence"]
    tr = [{"type": "bar", "name": "All years", "x": [x["name"] for x in rows], "y": [x["mean"] for x in rows],
           "marker": {"color": ["--pos" if x["mean"] >= 0 else "--neg" for x in rows]},
           "error_y": {"type": "data", "array": [x["se"] for x in rows], "color": "--muted", "thickness": 1, "width": 2},
           "customdata": [[x["up"] * 100, x["median"], x["n"]] for x in rows],
           "hovertemplate": "%{x}: avg %{y:+.2f}% · median %{customdata[1]:+.2f}% · up %{customdata[0]:.0f}% of %{customdata[2]}<extra></extra>"}]
    if pers:
        for e, col, vals in zip(r["eras"], ["--s1", "--s2"], pers["era_means"]):
            tr.append({"type": "scatter", "mode": "markers", "name": e, "x": [x["name"] for x in rows], "y": vals,
                       "marker": {"color": col, "size": 7 if key != "week" else 5, "symbol": "diamond"}})
    return {"kind": "chart", "wide": key == "week", "title": title, "help": help_, "height": height, "traces": tr,
            "layout": {"xaxis": {"type": "category"}, "yaxis": {"ticksuffix": "%", "title": {"text": "average return"}}, "legend": {"y": 1.18}}}


def timing_chart(counts, expected, names, title, help_, verdict):
    return {"kind": "chart", "verdict": verdict, "title": title, "help": help_, "height": 250,
            "traces": [{"type": "bar", "name": "Actual", "x": names, "y": counts, "marker": {"color": "--brand"}},
                       {"type": "scatter", "mode": "markers", "name": "Expected from random paths", "x": names, "y": expected,
                        "marker": {"color": "--ink", "size": 12, "symbol": "line-ew-open", "line": {"width": 2.5, "color": "--ink"}}}],
            "layout": {"xaxis": {"type": "category"}, "yaxis": {"title": {"text": "count"}}, "legend": {"y": 1.2}}}


def asset_page(aid):
    r = S[aid]
    eras = r["eras"]
    m, q, w = r["month"], r["quarter"], r["week"]
    pm = m["persistence"]
    month_v = test(r, "month spread")["verdict"]
    pers_txt = (f"Do the same months lead in both halves ({eras[0]} vs {eras[1]})? Rank correlation {pm['rho']:+.2f} (p = {fp(pm['p'])}; +1 = identical order)."
                if pm else "Too few years in one half to compare.")
    cards_best = [
        profile_chart(r, "month", MONTHS, f"Month of the year · best {', '.join(m['best'])} · worst {', '.join(m['worst'])}",
                      f"Average monthly return (bars, ± one standard error) and each half's average (diamonds). {pers_txt} "
                      f"Spread between months vs chance: p = {fp(m['p_spread'])}; after correction: {LABELS[month_v].lower()}."),
        profile_chart(r, "quarter", ["Q1", "Q2", "Q3", "Q4"], f"Quarter of the year · best {q['best'][0]} · worst {q['worst'][0]}",
                      f"Average quarterly return. Spread vs chance: p = {fp(q['p_spread'])}."),
    ]
    cards_best[0]["verdict"] = month_v
    pw = w["persistence"]
    wk_v = test(r, "week persistence")["verdict"] if any(t["name"] == "week persistence" for t in r["tests"]) else "no"
    cards_best.append(profile_chart(r, "week", None, f"Week of the year · best {', '.join(w['best'])} · worst {', '.join(w['worst'])}",
                                    f"Average return in each calendar week (ISO week 1 = first week of January; W11–W12 ≈ mid-March). "
                                    f"With 52 weeks some always look extreme; the test is whether the same weeks lead in both halves: rank correlation "
                                    f"{pw['rho']:+.2f} (p = {fp(pw['p'])}; after correction: {LABELS[wk_v].lower()})." if pw else "Average return in each calendar week.", height=280))
    cards_best[2]["verdict"] = wk_v
    ys = r["years"]
    yr_help = f"Calendar-year price return. {ys['up_share'] * 100:.0f}% of years were up."
    if "corr_with_nifty" in ys:
        yr_help += f" Correlation with the Nifty's years {ys['corr_with_nifty']:+.2f}; same direction as the Nifty in {ys['same_direction'] * 100:.0f}% of years."
    cards_best.append({"kind": "chart", "wide": True, "title": f"Every year · best {ys['best'][0]['year']} ({ys['best'][0]['ret']:+.0f}%) · worst {ys['worst'][0]['year']} ({ys['worst'][0]['ret']:+.0f}%)",
                       "help": yr_help, "height": 250,
                       "traces": [{"type": "bar", "x": [str(x["year"]) for x in ys["all"]], "y": [x["ret"] for x in ys["all"]],
                                   "marker": {"color": ["--pos" if x["ret"] >= 0 else "--neg" for x in ys["all"]]}, "hovertemplate": "%{x}: %{y:+.1f}%<extra></extra>"}],
                       "layout": {"showlegend": False, "xaxis": {"type": "category"}, "yaxis": {"ticksuffix": "%"}}})
    # timing
    T = r["timing"]
    timing = []
    for key, kind, title in (("year_month", "low", "Month of each year's low"), ("year_month", "high", "Month of each year's high"),
                             ("quarter_month", "low", "Month of the quarter holding each quarter's low"), ("quarter_month", "high", "Month of the quarter holding each quarter's high"),
                             ("month_part", "low", "Part of the month holding each month's low"), ("month_part", "high", "Part of the month holding each month's high")):
        x = T[key][kind]
        t = test(r, f"{key} {kind}")
        eh = "; ".join(f"{h}: most often {x['eras'][h]['top']} (p = {x['eras'][h]['p']:.2f})" for h in eras)
        timing.append({"v": t["verdict"], "card": timing_chart(x["counts"], x["expected"], T[key]["names"], title,
                       f"{x['n']} periods. Bars: how many turned in each slot; marks: what random paths with the same moves give (drift alone pushes yearly lows early and highs late). "
                       f"Most over expected: {x['top']} (+{x['top_excess']:.1f}). p = {t['p']:.3f}, after correction {t['p_adj']:.2f}. {eh}.", t["verdict"])})
    for kind, nm in (("lows", "10% swing lows"), ("highs", "10% swing highs")):
        x = r["swings"][kind]
        t = test(r, f"swing {kind}")
        timing.append({"v": t["verdict"], "card": timing_chart(x["counts"], x["expected"], MONTHS, f"Month of {nm}",
                       f"{x['n']} {nm} (turns after a 10% move). Most over expected: {x['top']} (+{x['top_excess']:.1f}). p = {t['p']:.3f}, after correction {t['p_adj']:.2f}.",
                       t["verdict"])})
    shown = [c["card"] for c in timing if c["v"] in ("holds", "era")]
    hidden = [c["card"] for c in timing if c["v"] not in ("holds", "era")]
    passes = [t for t in r["tests"] if t["verdict"] in ("holds", "era")]
    return {"id": aid, "short": SHORT[aid], "name": r["name"], "eras": eras, "start": r["start"], "end": r["end"],
            "best": cards_best, "timing_shown": shown, "timing_hidden": hidden,
            "passes": [{"name": t["name"], "v": t["verdict"], "p_adj": t["p_adj"]} for t in passes]}


def march_section():
    rows = []
    for aid, r in S.items():
        mo = {x["name"]: x for x in r["month"]["rows"]}
        wk = {x["name"]: x for x in r["week"]["rows"]}
        yl = r["timing"]["year_month"]["low"]
        sl = r["swings"]["lows"]
        rows.append([SHORT[aid], f"{mo['Mar']['mean']:+.1f}% ({mo['Mar']['up'] * 100:.0f}% up)", f"{mo['Apr']['mean']:+.1f}% ({mo['Apr']['up'] * 100:.0f}% up)",
                     f"{(wk['W11']['mean'] + wk['W12']['mean']) / 2:+.2f}%", f"{yl['counts'][2]} vs {yl['expected'][2]:.1f}", f"{sl['counts'][2]} vs {sl['expected'][2]:.1f}"])
    ins = {"kind": "table", "wide": True, "title": "Where it was found (in-sample)",
           "help": "March and April average monthly return (share of years up), the average of ISO weeks 11–12 (about 9–22 March), and how many yearly lows and 10% swing lows "
                   "fell in March vs what random paths with the same moves give. The pattern is much stronger in the smaller stocks than in the Nifty.",
           "columns": ["Asset", "March", "April", "Weeks 11–12", "Yearly lows in March", "Swing lows in March"], "rows": rows}
    av = O["april_vs_march"]
    oos = {"kind": "table", "wide": True, "title": f"Fresh test on {len(O['stocks'])} other stocks, chosen before looking (2008–2026)",
           "help": "Average March and April monthly return across the stocks, the April-minus-March gap, its one-sided p (whole panel shuffled by date, keeping co-movement), "
                   f"and how many stocks had April above March. Yearly lows in March: {O['yearly_low_in_march']['march_lows']} of {O['yearly_low_in_march']['stock_years']} stock-years "
                   f"vs {O['yearly_low_in_march']['expected']} expected. Mid-March weeks: {O['mid_march_weeks'][0]['w11_12_minus_rest']:+.2f}% a week vs the rest "
                   f"(p = {O['mid_march_weeks'][0]['p_one_sided']:.3f}); without 2008 and 2020 {O['mid_march_weeks'][1]['w11_12_minus_rest']:+.2f}% (p = {O['mid_march_weeks'][1]['p_one_sided']:.2f}).",
           "columns": ["Sample", "March", "April", "April − March", "p", "Stocks April > March"],
           "rows": [[t["label"], f"{t['march']:+.2f}%", f"{t['april']:+.2f}%", f"{t['apr_minus_mar']:+.2f} pts", f"{t['p_one_sided']:.3f}",
                     f"{t['stocks_april_above_march']}/{t['stocks']}"] for t in av]}
    by = O["by_year"]
    yrs = sorted(by)
    by_chart = {"kind": "chart", "wide": True, "title": "Which years carry it",
                "help": f"April minus March, averaged across the {len(O['stocks'])} fresh stocks, for each year. A few sell-offs that bottomed in March (2008–09, the 2020 Covid crash, 2024, 2026) "
                        f"make the whole average; the median year is {O['by_year_median']:+.1f} points, i.e. nothing. Labels: how many of the stocks made their yearly low in March.",
                "height": 280,
                "traces": [{"type": "bar", "x": yrs, "y": [by[y] for y in yrs], "marker": {"color": ["--pos" if by[y] >= 0 else "--neg" for y in yrs]},
                            "text": [str(O["march_lows_by_year"].get(y, "")) for y in yrs], "textposition": "outside", "cliponaxis": False,
                            "hovertemplate": "%{x}: April − March %{y:+.1f} pts<extra></extra>"}],
                "layout": {"showlegend": False, "xaxis": {"type": "category"}, "yaxis": {"ticksuffix": " pts", "title": {"text": "April − March"}}}}
    return [ins, oos, by_chart]


def expiry_section():
    """Cards for the expiry-to-month-start window (research/expiry_window.py)."""
    path = ROOT / "research" / "out" / "expiry_window.json"
    if not path.exists():
        return [], None
    E = json.loads(path.read_text())
    nf, sx = E["nifty"], E["sensex"]
    era_rows = []
    for mk in (nf, sx):
        for era, v in mk["eras"].items():
            share = "–" if v["share_of_gains"] is None else (f"{v['share_of_gains'] * 100:.0f}%" if v["share_of_gains"] <= 1 else "all of it (rest lost money)")
            era_rows.append([mk["name"], era, f"{v['windows']}", f"{v['share_of_days'] * 100:.0f}%", f"{v['in_pct_yr']:+.1f}%", f"{v['out_pct_yr']:+.1f}%", share])
    table = {"kind": "table", "wide": True, "verdict": "holds", "title": "Return inside the window vs every other day",
             "help": "The window runs from the trading day after the monthly index F&O expiry (last Thursday until Aug 2025, last Tuesday since) to the 3rd trading day of the next "
                     "month: about 5 trading days, a quarter of the month. Returns are annualised averages of daily moves. 'Share of gains' is how much of the total rise came "
                     "inside the window. It is weaker since 2016, when more money chased it, and has kept working since the switch to Tuesday expiry (16 windows so far).",
             "columns": ["Index", "Period", "Windows", "Share of days", "In the window", "All other days", "Share of gains"], "rows": era_rows}
    ks = [int(k) for k in nf["by_day_vs_expiry"]]
    vals = [nf["by_day_vs_expiry"][str(k)] for k in ks]
    by_day = {"kind": "chart", "title": "Nifty: average return on each trading day around expiry",
              "help": f"Day 0 = monthly expiry day. Bars in the window colour (days 1–5) are the window on most months; the dashed line is an average day "
                      f"({nf['all_days_avg_pct']:+.3f}%). {nf['start'][:4]}–{nf['end'][:4]}, {nf['eras']['All']['windows']} expiries.",
              "height": 280,
              "traces": [{"type": "bar", "x": ks, "y": vals, "marker": {"color": ["--brand" if 1 <= k <= 5 else "--muted@0.45" for k in ks]},
                          "hovertemplate": "day %{x}: %{y:+.3f}%<extra></extra>", "showlegend": False},
                         {"type": "scatter", "mode": "lines", "x": [ks[0], ks[-1]], "y": [nf["all_days_avg_pct"]] * 2, "name": "average day",
                          "line": {"color": "--ink", "dash": "dash", "width": 1.5}}],
              "layout": {"xaxis": {"title": {"text": "trading days from expiry"}, "dtick": 2, "tickangle": 0}, "yaxis": {"ticksuffix": "%"}, "legend": {"y": 1.18}}}
    sk = [int(k) for k in nf["shifted"]]
    shifted = {"kind": "chart", "title": "The same window slid earlier or later in the month",
               "help": "Annualised return of a window of the same shape moved k trading days. Only the real placement (0) earns this much; "
                       f"the best slid version reaches {max(v for k, v in nf['shifted'].items() if abs(int(k)) >= 3):.0f}%/yr on the Nifty "
                       f"and {max(v for k, v in sx['shifted'].items() if abs(int(k)) >= 3):.0f}% on the Sensex.",
               "height": 280,
               "traces": [{"type": "scatter", "mode": "lines+markers", "name": "Nifty", "x": sk, "y": [nf["shifted"][str(k)] for k in sk],
                           "line": {"color": "--brand", "width": 2}, "marker": {"size": 5}},
                          {"type": "scatter", "mode": "lines+markers", "name": "Sensex", "x": sk, "y": [sx["shifted"][str(k)] for k in sk],
                           "line": {"color": "--s1", "width": 2}, "marker": {"size": 5}}],
               "layout": {"xaxis": {"title": {"text": "shift (trading days)"}, "zeroline": True}, "yaxis": {"ticksuffix": "%", "title": {"text": "per year"}}, "legend": {"y": 1.18}}}
    yrs = sorted(nf["by_year"], key=int)
    by_year = {"kind": "chart", "wide": True, "title": f"Nifty, year by year · the window beat the rest in {nf['years_window_beat_rest']} years (Sensex {sx['years_window_beat_rest']})",
               "help": "Annualised average daily return inside the window and on all other days, each calendar year. 2026 runs to the latest close.",
               "height": 270,
               "traces": [{"type": "bar", "name": "In the window", "x": yrs, "y": [nf["by_year"][y][0] for y in yrs], "marker": {"color": "--brand"}},
                          {"type": "bar", "name": "All other days", "x": yrs, "y": [nf["by_year"][y][1] for y in yrs], "marker": {"color": "--muted@0.5"}}],
               "layout": {"barmode": "group", "xaxis": {"type": "category"}, "yaxis": {"ticksuffix": "%"}, "legend": {"y": 1.18}}}
    up = {"kind": "table", "title": "Next windows",
          "help": "Projected from the last-Tuesday rule. An NSE holiday on expiry day moves expiry to the previous trading day, and holidays inside the window lengthen it by a day.",
          "columns": ["Monthly expiry", "Window", "Weekdays"], "rows": [[u["expiry"], u["window"], str(u["trading_days"])] for u in E["upcoming"]]}
    a, s16 = nf["eras"]["All"], nf["eras"]["Apr 2016 on"]
    summary = {"v": "holds", "t": "The month-end flow window",
               "d": f"From the day after monthly F&O expiry to the 3rd trading day of the next month ({a['share_of_days'] * 100:.0f}% of days) the Nifty earned "
                    f"{a['share_of_gains'] * 100:.0f}% of all its gains since 2007 ({a['in_pct_yr']:+.0f}%/yr in the window, {a['out_pct_yr']:+.1f}% outside). "
                    f"Weaker since 2016 ({s16['share_of_gains'] * 100:.0f}% of gains) but still working after the move to Tuesday expiry."}
    return [table, by_day, shifted, by_year, up], summary


def main():
    assets = [asset_page(a) for a in S]
    ma = O["april_vs_march"]
    expiry_cards, expiry_summary = expiry_section()
    summary = [
        {"v": "episodic", "t": "March low, April rebound",
         "d": f"Found in the Nifty and 4 of the 5 stocks (yearly and swing lows bunch in March; April strong), and it shows up again in {len(O['stocks'])} fresh stocks "
              f"(April beat March by {ma[0]['apr_minus_mar']:+.1f} points, p = {ma[0]['p_one_sided']:.3f}). But it comes from a few sell-offs that bottomed in March; "
              f"without 2008 and 2020 it fades (p = {ma[1]['p_one_sided']:.2f}) and the median year shows nothing. India's fiscal year-end (advance tax, tax-loss selling) "
              f"may make March the month crashes tend to end, but it is not a reliable yearly swing."},
        {"v": "holds", "t": "A few stock-specific calendars",
         "d": "Amara Raja: weak March, strong April, and the month order repeats across both halves of its history. "
              "DCB Bank: 10% swing lows cluster in March. Gulf Oil: the same calendar weeks tend to lead in both halves. Castrol: yearly lows in March, mainly since 2017."},
        {"v": "no", "t": "Nifty: no best month, week, quarter or turning point",
         "d": "The Nifty's best months (Dec, Jul, Feb) and worst (Oct, Mar, May) don't repeat across eras (rank correlation −0.34). Yearly highs and lows, quarter turns "
              "and month turns fall where random paths put them."},
    ]
    if expiry_summary:
        summary.insert(0, expiry_summary)
    data = {"labels": LABELS, "summary": summary, "expiry": expiry_cards, "march": march_section(), "assets": assets}
    OUT.mkdir(exist_ok=True)
    (OUT / "data.js").write_text("window.ST = " + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";\n")
    print(f"→ {OUT / 'data.js'} ({(OUT / 'data.js').stat().st_size // 1024} KB)")
    for a in assets:
        print(a["short"], a["passes"])


if __name__ == "__main__":
    main()
