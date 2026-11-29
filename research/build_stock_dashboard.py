"""Build the standalone Stock Calendar Cycles dashboard (stock-calendar/data.js).

Run research/fetch_stocks.py and research/stock_calendar.py first, then:
    .venv/bin/python research/build_stock_dashboard.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import build_calendar_dashboard as B  # noqa: E402  (shared chart and verdict helpers)
from nifty_calendar import trading_positions  # noqa: E402
from stock_calendar import load_stock  # noqa: E402

S = json.loads((ROOT / "research" / "out" / "stocks_calendar.json").read_text())
NIFTY = json.loads((ROOT / "research" / "out" / "calendar.json").read_text())
OUT = ROOT / "stock-calendar"
MONTHS, DAYS = B.MONTHS, B.DAYS
NIFTY_HALVES = {"1990–2007": ("1990-01-01", "2007-12-31"), "2008–2026": ("2008-01-01", "2026-12-31")}

# Tests shown side by side for every stock: (scale, event name prefix, which measure, label)
COMPARE = [
    ("week", "Monday vs other days", "volatility", "Mondays move more"),
    ("week", "Monday vs other days", "returns", "Monday returns differ"),
    ("week", "Weekly expiry day", "volatility", "Weekly expiry day moves (2019–)"),
    ("month", "Turn of month, days after expiry removed", "returns", "Turn of the month"),
    ("month", "Expiry week", "returns", "Week before monthly expiry"),
    ("month", "Day after expiry, turn-of-month days removed", "returns", "Day after monthly expiry"),
    ("month", "First 5 trading days", "returns", "First 5 days of the month"),
    ("quarter", "Last 5 days of a quarter", "returns", "Quarter-end (last 5 days)"),
    ("quarter", "Results season", "returns", "Results season"),
    ("quarter", "Quarter of the year", "returns", "Quarter of the year"),
    ("year", "April", "returns", "April (new fiscal year)"),
    ("year", "Nov–Apr vs May–Oct", "returns", "Sell in May"),
    ("year", "December", "returns", "December"),
    ("year", "Union Budget", "volatility", "Budget-week moves"),
]


def use(res, halves):
    """Point the shared helpers at one stock's results."""
    B.C = res
    B.HALVES = halves
    B.COL = dict(zip(halves, ["--s1", "--s2"]))


def find(res, scale, prefix, key="events"):
    rows = res[key][scale]
    for i, t in enumerate(res["events"][scale]):
        if t["name"].startswith(prefix):
            return i, rows[i]
    raise KeyError(prefix)


def cell(res, halves, scale, prefix, what, has_excess=True):
    use(res, halves)
    i, t = find(res, scale, prefix)
    row = t[what]
    v = B.verdict(row, t["kind"])
    gap = None
    if t["kind"] == "diff":
        gap = (row["in"] / row["out"] - 1) * 100 if what == "volatility" else (row["in"] - row["out"]) * 250
    out = {"v": v, "gap": None if gap is None else round(gap, 0), "p_adj": row["p_adj"], "unit": "%" if what == "volatility" else "%/yr"}
    if has_excess and what == "returns" and v in ("holds", "era", "hint"):
        ex = res["events_excess"][scale][i]["returns"]
        out["own"] = bool(ex["p_adj"] < 0.05)
        out["ex_p_adj"] = ex["p_adj"]
    return out


def compare_table():
    stocks = list(S)
    rows = []
    for scale, prefix, what, label in COMPARE:
        r = {"label": label, "scale": scale, "what": what, "cells": {}}
        for sym in stocks:
            res = S[sym]
            r["cells"][sym] = cell(res, {e: None for e in res["eras"]} | era_ranges(res), scale, prefix, what)
        r["cells"]["NIFTY"] = cell(NIFTY, NIFTY_HALVES, scale, prefix, what, has_excess=False)
        rows.append(r)
    return {"columns": [{"id": s, "name": S[s]["name"].replace(" Energy & Mobility", "").replace(" Lubricants", "")} for s in stocks] + [{"id": "NIFTY", "name": "Nifty 50"}],
            "rows": rows}


def era_ranges(res):
    a, b = res["eras"]
    return {a: (res["basics"]["start"], None), b: (None, res["basics"]["end"])}


def halves_for(res, r):
    a, b = res["eras"]
    cut = pd.Timestamp(int(b[:4]), 1, 1)
    return {a: (f"{r.index[0]:%Y-%m-%d}", f"{cut - pd.Timedelta(days=1):%Y-%m-%d}"), b: (f"{cut:%Y-%m-%d}", f"{r.index[-1]:%Y-%m-%d}")}


def event_rows(res, scale):
    rows = B.event_rows(scale)
    for i, row in enumerate(rows):
        ex = res["events_excess"][scale][i]["returns"]
        row["ex_adj"] = ex["p_adj"]
        row["ex_v"] = B.verdict(ex, res["events"][scale][i]["kind"])
    return rows


def stock_page(sym):
    res = S[sym]
    c, r, d, notes = load_stock(sym)
    halves = halves_for(res, r)
    use(res, halves)
    a, b = res["eras"]
    idx = r.index
    dowl = np.where(idx.dayofweek < 5, idx.dayofweek, -1)
    m = dowl >= 0
    pos, cnt, qpos, _ = trading_positions(idx)
    back = pos - cnt - 1
    mlab = np.where(pos <= 6, "+" + pos.astype(str), np.where(back >= -6, back.astype(str), "mid"))
    morder = ["-6", "-5", "-4", "-3", "-2", "-1", "+1", "+2", "+3", "+4", "+5", "+6", "mid"]
    mnames = ["6th last", "5th last", "4th last", "3rd last", "2nd last", "Last day", "Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Mid-month"]
    wq = np.minimum((qpos - 1) // 5 + 1, 13)
    eras_txt = f"each half of its history ({a} and {b})"
    sh = res["shapes"]
    shx = res["shapes_excess"]

    def shape(k):
        return {"name": sh[k]["name"], "ret_p": sh[k]["returns"]["p_adj"], "vol_p": sh[k]["volatility"]["p_adj"], "ex_p": shx[k]["returns"]["p_adj"]}

    week = {"id": "week", "title": "Week", "lead": "Within the trading week: weekday profile, Mondays and the weekly index-option expiry.", "shape": shape("week"),
            "panels": [B.profile_chart(r[m], dowl[m], [0, 1, 2, 3, 4], DAYS, "Return by day of the week", f"Average daily return by weekday, {eras_txt}; bars show ± one standard error."),
                       B.profile_chart(r[m], dowl[m], [0, 1, 2, 3, 4], DAYS, "Size of daily moves by day of the week",
                                       "Average absolute daily move. A Monday move carries the whole weekend's news, so it is usually the largest.", what="volatility")],
            "events": event_rows(res, "week")}
    month = {"id": "month", "title": "Month", "lead": "Within the month: trading-day profile, turn of the month, early-month inflows and the monthly F&O expiry.", "shape": shape("month"),
             "panels": [B.profile_chart(r, mlab, morder, mnames, "Return by trading day of the month",
                                        f"Average daily return by position in the month, {eras_txt}. Shaded: the turn of the month (last day + first three).",
                                        shade=[4.5, 8.5], height=320) | {"wide": True}],
             "events": event_rows(res, "month")}
    quarter = {"id": "quarter", "title": "Quarter", "lead": "Within the quarter: week of the quarter, quarter-end, the first days of a quarter and results season.", "shape": shape("quarter"),
               "panels": [B.profile_chart(r, wq, list(range(1, 14)), [f"W{i}" for i in range(1, 14)], "Return by week of the quarter",
                                          f"Average daily return in each week of the quarter (W1 = first five trading days), {eras_txt}. Results usually land in W3–W8.",
                                          height=300) | {"wide": True}],
               "events": event_rows(res, "quarter")}
    y = res["yearly"]
    seas = {"kind": "chart", "wide": True, "title": "The average year",
            "help": "Average cumulative return through the year by trading day, for each half of the history. Shared bends matter; the overall slope is just the stock's drift.",
            "height": 320,
            "traces": [{"type": "scatter", "mode": "lines", "name": k, "x": list(range(1, len(v) + 1)), "y": v,
                        "line": {"color": {a: "--s1", b: "--s2"}.get(k, "--ink"), "width": 2.4 if k == "All years" else 1.6}} for k, v in y["seasonal_path"].items()],
            "layout": {"xaxis": {"title": {"text": "trading day of the year"}, "tickvals": [1, 21, 42, 63, 84, 105, 126, 147, 168, 189, 210, 231], "ticktext": MONTHS},
                       "yaxis": {"ticksuffix": "%", "title": {"text": "cumulative return"}}}}
    hm = y["heatmap"]
    heat = {"kind": "heatmap", "title": "Every month", "help": "Monthly return, one row per year. Green up, red down; the colour saturates at ±12%.",
            "years": hm["years"], "values": hm["values"], "months": MONTHS}
    ms = y["month_stats"]
    stats = {"kind": "table", "title": "Month-of-year scorecard",
             "help": f"Average and median monthly return and the share of up months. Month-to-month spread vs chance: adjusted p = {sh['year']['returns']['p_adj']:.2f}.",
             "columns": ["Month", "Average", "Median", "Up months", "Years"],
             "rows": [[MONTHS[int(k) - 1], f"{v['mean']:+.2f}%", f"{v['median']:+.2f}%", f"{v['up_share'] * 100:.0f}%", v["n"]] for k, v in ms.items() if v["n"]]}
    fy = y["fiscal_years"]
    fyc = {"kind": "chart", "wide": True, "title": "Fiscal years (April–March)", "help": "Return in each fiscal year (first and last may be partial).", "height": 260,
           "traces": [{"type": "bar", "x": list(fy), "y": list(fy.values()), "marker": {"color": ["--pos" if v >= 0 else "--neg" for v in fy.values()]}, "name": "Return"}],
           "layout": {"showlegend": False, "yaxis": {"ticksuffix": "%"}}}
    year = {"id": "year", "title": "Year", "lead": "Across the year: seasonality, the Union Budget, the fiscal year and December.", "shape": shape("year"),
            "panels": [seas, heat, stats, fyc], "events": event_rows(res, "year")}

    # Findings for this stock: everything that holds up or holds in one era, plus a near-miss list.
    finds = []
    for scale in ("week", "month", "quarter", "year"):
        for i, t in enumerate(res["events"][scale]):
            if "overlaps turn of month" in t["name"] or t["name"].startswith("Turn of the month (last"):
                continue  # shown through the cleaner versions
            for what in ("returns", "volatility"):
                row = t[what]
                v = B.verdict(row, t["kind"])
                if v in ("holds", "era"):
                    own = None
                    if what == "returns":
                        own = res["events_excess"][scale][i]["returns"]["p_adj"] < 0.05
                    if t["kind"] == "diff":
                        size = (f"{(row['in'] - row['out']) * 250:+.0f}% a year if every day were like these" if what == "returns"
                                else f"daily moves {(row['in'] / row['out'] - 1) * 100:+.0f}% vs other days")
                    else:
                        size = "differences between groups"
                    finds.append({"v": v, "t": f"{t['name']} — {'return' if what == 'returns' else 'size of moves'}",
                                  "d": f"{size}; adjusted p = {row['p_adj']:.3f}." + ("" if own is None else (" Belongs to the stock (holds vs the Nifty)." if own else " Mostly the market (fades vs the Nifty)."))})
    for k in ("week", "month", "quarter", "year"):
        for what in ("returns", "volatility"):
            row = sh[k][what]
            v = B.verdict(row, "spread")
            if v in ("holds", "era"):
                finds.append({"v": v, "t": f"{sh[k]['name']} — {'return' if what == 'returns' else 'size of moves'} profile", "d": f"adjusted p = {row['p_adj']:.3f}."})
    order = {"holds": 0, "era": 1}
    finds.sort(key=lambda f: order[f["v"]])
    bas = res["basics"]
    return {"id": sym, "name": res["name"], "sector": res["sector"], "eras": res["eras"], "basics": bas, "cleaning": res["cleaning"],
            "findings": finds, "sections": [week, month, quarter, year]}


def main():
    data = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d"), "verdict_labels": B.VLABEL, "compare": compare_table(),
            "stocks": [stock_page(s) for s in S]}
    OUT.mkdir(exist_ok=True)
    (OUT / "data.js").write_text("window.STK = " + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";\n")
    print(f"→ {OUT / 'data.js'} ({(OUT / 'data.js').stat().st_size // 1024} KB)")
    for s in data["stocks"]:
        print(s["name"], [(f["v"], f["t"]) for f in s["findings"]])


if __name__ == "__main__":
    main()
