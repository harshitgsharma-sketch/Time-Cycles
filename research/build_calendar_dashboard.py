"""Build the standalone Nifty Calendar Cycles dashboard (nifty-calendar/data.js).

Run research/nifty_calendar.py first, then:
    .venv/bin/python research/build_calendar_dashboard.py
Open nifty-calendar/index.html through any static server.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
from nifty_calendar import HALVES, expiry_days, load, trading_positions  # noqa: E402

C = json.loads((ROOT / "research" / "out" / "calendar.json").read_text())
OUT = ROOT / "nifty-calendar"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
COL = {"1990–2007": "--s1", "2008–2026": "--s2"}


def rnd(a, nd=3):
    return [None if v is None or not np.isfinite(v) else round(float(v), nd) for v in a]


# ------------------------------------------------------------- verdicts

def verdict(row, kind):
    """Combine full-sample adjusted p with the two halves."""
    p, a = row["p"], row["p_adj"]
    halves = [row[h]["p"] for h in HALVES if h in row]
    both = len(halves) == 2 and all(x < 0.10 for x in halves)
    if kind == "diff" and len(halves) == 2:
        signs = [np.sign(row[h].get("in_minus_out", 0)) for h in HALVES]
        both = both and signs[0] == signs[1]
    if a < 0.05 and (both or len(halves) < 2):
        return "holds"
    if a < 0.05:
        return "era"   # passes after correction, but only one era carries it
    if p < 0.10:
        return "hint"
    return "no"


VLABEL = {"holds": "Holds up", "era": "One era only", "hint": "Weak hint", "no": "No pattern"}


def event_rows(scale):
    rows = []
    for t in C["events"][scale]:
        rr, vv = t["returns"], t["volatility"]
        if t["kind"] == "diff":
            ret = f"{(rr['in'] - rr['out']) * 250:+.0f}%/yr"  # annualised gap in daily return
            vol = f"{(vv['in'] / vv['out'] - 1) * 100:+.0f}%"
        else:
            ret = vol = "by group"
        rows.append({"name": t["name"], "ret": ret, "ret_p": rr["p"], "ret_adj": rr["p_adj"], "ret_v": verdict(rr, t["kind"]),
                     "vol": vol, "vol_p": vv["p"], "vol_adj": vv["p_adj"], "vol_v": verdict(vv, t["kind"]),
                     "halves": {h: [rr.get(h, {}).get("p"), vv.get(h, {}).get("p")] for h in HALVES}})
    return rows


# ------------------------------------------------------------- charts

def profile_chart(r, labels, order, names, title, help_, what="returns", scale=1.0, unit="%", height=300, shade=None):
    traces = []
    for h, (a, b) in HALVES.items():
        m = (r.index >= a) & (r.index <= b)
        vals = (r[m] if what == "returns" else r[m].abs())
        g = pd.Series(vals.values, index=np.asarray(labels)[m]).groupby(level=0)
        mean = g.mean().reindex(order) * scale
        se = g.sem().reindex(order) * scale
        traces.append({"type": "bar", "name": h, "x": names, "y": rnd(mean.values), "marker": {"color": COL[h]},
                       "error_y": {"type": "data", "array": rnd(se.values), "color": "--muted", "thickness": 1, "width": 3},
                       "hovertemplate": "%{x}<br>" + h + ": %{y:.3f}" + unit + "<extra></extra>"})
    shapes = []
    if shade:
        shapes.append({"type": "rect", "xref": "x", "yref": "paper", "x0": shade[0], "x1": shade[1], "y0": 0, "y1": 1,
                       "fillcolor": "--pos@0.10", "line": {"width": 0}, "layer": "below"})
    return {"kind": "chart", "title": title, "help": help_, "height": height, "traces": traces,
            "layout": {"barmode": "group", "xaxis": {"type": "category"}, "yaxis": {"ticksuffix": unit, "title": {"text": "avg daily return" if what == "returns" else "avg size of daily move"}},
                       "shapes": shapes}}


def week_section(r):
    sh = C["shapes"]["week"]
    dow = r.index.dayofweek.values
    return {
        "id": "week", "title": "Week", "lead": "Within the trading week: weekday profile, Mondays and weekly option expiry.",
        "shape": {"name": sh["name"], "ret_p": sh["returns"]["p_adj"], "vol_p": sh["volatility"]["p_adj"]},
        "panels": [
            profile_chart(r, dow, [0, 1, 2, 3, 4], DAYS, "Return by day of the week",
                          "Average daily return by weekday, each half of the sample (± one standard error). The strong Wednesday and weak Monday of "
                          "1990–2007 came from the old weekly settlement cycle; since 2008 the bars are within noise of each other."),
            profile_chart(r, dow, [0, 1, 2, 3, 4], DAYS, "Size of daily moves by day of the week",
                          "Average absolute daily move. Mondays move about 15% more in both halves, because a Monday return covers the whole weekend's news "
                          "(three calendar days). That is a real and stable rhythm, but it is about risk, not direction.", what="volatility"),
        ],
        "events": event_rows("week"),
    }


def month_section(r):
    idx = r.index
    pos, cnt, _, _ = trading_positions(idx)
    back = pos - cnt - 1
    lab = np.where(pos <= 6, "+" + pos.astype(str), np.where(back >= -6, back.astype(str), "mid"))
    order = ["-6", "-5", "-4", "-3", "-2", "-1", "+1", "+2", "+3", "+4", "+5", "+6", "mid"]
    names = ["6th last", "5th last", "4th last", "3rd last", "2nd last", "Last day", "Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Mid-month"]
    sh = C["shapes"]["month"]
    tm = next(t for t in C["events"]["month"] if t["name"].startswith("Turn of the month"))
    gap = (tm["returns"]["in"] - tm["returns"]["out"])
    share = tm["returns"]["share_in"]
    total = float(r.mean())
    tom_share = tm["returns"]["in"] * share / total
    mexp = expiry_days(idx)
    # Returns relative to monthly expiry (2000–).
    rel = np.full(len(idx), None, dtype=object)
    for d in mexp:
        i = idx.get_loc(d)
        for k in range(-4, 4):
            if 0 <= i + k < len(idx):
                rel[i + k] = k
    m2000 = idx >= "2000-06-12"
    rel_s = pd.Series(rel, index=idx)[m2000]
    rr = r[m2000]
    keep = rel_s.notna()
    g = pd.Series(rr[keep].values, index=rel_s[keep].astype(int).values).groupby(level=0)
    tom_flag = pd.Series(((pos <= 3) | (pos == cnt)), index=idx)[m2000][keep].values
    g2 = pd.Series(rr[keep].values[~tom_flag], index=rel_s[keep].astype(int).values[~tom_flag]).groupby(level=0)
    xs = [f"{k:+d} day" if k else "Expiry" for k in range(-4, 4)]
    exp_chart = {"kind": "chart", "title": "Around monthly F&O expiry (2000–)",
                 "help": "Average return on each trading day around the monthly Nifty expiry (last Thursday; last Tuesday since Sep 2025). The jump the day after "
                         "expiry shrinks once turn-of-month days are taken out, because that day often is the last day of the month.",
                 "height": 280,
                 "traces": [{"type": "bar", "name": "All days", "x": xs, "y": rnd(g.mean().reindex(range(-4, 4)).values), "marker": {"color": "--s1"}},
                            {"type": "bar", "name": "Turn-of-month days removed", "x": xs, "y": rnd(g2.mean().reindex(range(-4, 4)).values), "marker": {"color": "--s2"}}],
                 "layout": {"barmode": "group", "xaxis": {"type": "category"}, "yaxis": {"ticksuffix": "%", "title": {"text": "avg daily return"}}}}
    return {
        "id": "month", "title": "Month", "lead": "Within the month: trading-day profile, turn of the month, salary-week inflows and F&O expiry.",
        "shape": {"name": sh["name"], "ret_p": sh["returns"]["p_adj"], "vol_p": sh["volatility"]["p_adj"]},
        "callout": f"The last trading day and the first three of each month are 20% of all days but have earned about {tom_share * 100:.0f}% of the Nifty's total gain since 1990 "
                   f"(+{tm['returns']['in']:.3f}% a day vs +{tm['returns']['out']:.3f}% on other days). It holds in both halves of the sample and with expiry days taken out.",
        "panels": [
            profile_chart(r, lab, order, names, "Return by trading day of the month",
                          "Average daily return by position in the month, each half of the sample (± one standard error). Shaded: the turn of the month.",
                          shade=[4.5, 8.5], height=320),
            exp_chart,
        ],
        "events": event_rows("month"),
    }


def quarter_section(r):
    _, _, qpos, _ = trading_positions(r.index)
    wq = np.minimum((qpos - 1) // 5 + 1, 13)
    sh = C["shapes"]["quarter"]
    return {
        "id": "quarter", "title": "Quarter", "lead": "Within the quarter: week of the quarter, quarter-end window dressing, the start of a quarter and results season.",
        "shape": {"name": sh["name"], "ret_p": sh["returns"]["p_adj"], "vol_p": sh["volatility"]["p_adj"]},
        "panels": [profile_chart(r, wq, list(range(1, 14)), [f"W{i}" for i in range(1, 14)], "Return by week of the quarter",
                                 "Average daily return in each week of the quarter (W1 = first five trading days). Results season falls around W3–W7; "
                                 "the last week holds the quarter-end. No week stands out once both halves are compared.", height=300) | {"wide": True}],
        "events": event_rows("quarter"),
    }


def year_section(r):
    y = C["yearly"]
    sh = C["shapes"]["year"]
    sp = y["seasonal_path"]
    seas = {"kind": "chart", "wide": True, "title": "The average year",
            "help": "Average cumulative return through the year by trading day, for each era. A rising line is just the market's long-run drift; look for "
                    "bends that both eras share. October dips and December strength appear in the all-years line but the eras disagree on most of the rest.",
            "height": 320,
            "traces": [{"type": "scatter", "mode": "lines", "name": k, "x": list(range(1, len(v) + 1)), "y": v,
                        "line": {"color": {"1991–2007": "--s1", "2008–2026": "--s2", "All years": "--ink"}[k], "width": 2.4 if k == "All years" else 1.6}}
                       for k, v in sp.items()],
            "layout": {"xaxis": {"title": {"text": "trading day of the year"}, "tickvals": [1, 21, 42, 63, 84, 105, 126, 147, 168, 189, 210, 231],
                                 "ticktext": MONTHS}, "yaxis": {"ticksuffix": "%", "title": {"text": "cumulative return"}}}}
    hm = y["heatmap"]
    heat = {"kind": "heatmap", "title": "Every month since 1991",
            "help": "Monthly Nifty return, one row per year. Green up, red down; the colour saturates at ±12%. Read down a column to see how inconsistent each month is.",
            "years": hm["years"], "values": hm["values"], "months": MONTHS}
    ms = y["month_stats"]
    stats = {"kind": "table", "title": "Month-of-year scorecard",
             "help": f"Average and median monthly return and the share of up months, 1991–2026. The spread between months is no larger than chance "
                     f"(adjusted p = {sh['returns']['p_adj']:.2f}). Median and mean often disagree, so one or two big years drive most averages.",
             "columns": ["Month", "Average", "Median", "Up months", "Years"],
             "rows": [[MONTHS[int(k) - 1], f"{v['mean']:+.2f}%", f"{v['median']:+.2f}%", f"{v['up_share'] * 100:.0f}%", v["n"]] for k, v in ms.items()]}
    jb = y["january_barometer"]
    jan = {"kind": "chart", "title": "January barometer",
           "help": f"January's return (across) vs the rest of the year (up). Correlation {jb['corr']:+.2f} (p = {jb['p']:.2f}): January says nothing about February–December. "
                   f"After a down January the rest of the year averaged {jb['rest_after_down_jan']:+.0f}%, after an up January {jb['rest_after_up_jan']:+.0f}%.",
           "height": 300,
           "traces": [{"type": "scatter", "mode": "markers+text", "x": [p[0] for p in jb["pairs"]], "y": [p[1] for p in jb["pairs"]],
                       "text": [str(1991 + i)[2:] for i in range(len(jb["pairs"]))], "textposition": "top center", "textfont": {"size": 9, "color": "--muted"},
                       "marker": {"color": "--s1", "size": 7}, "name": "Year", "hovertemplate": "Jan %{x:.1f}%<br>Feb–Dec %{y:.1f}%<extra></extra>"}],
           "layout": {"showlegend": False, "xaxis": {"ticksuffix": "%", "title": {"text": "January"}}, "yaxis": {"ticksuffix": "%", "title": {"text": "rest of year"}}}}
    ec = y["election_cycle"]
    lab = ["Result year", "Year 1", "Year 2", "Year 3", "Year 4+"]
    elec = {"kind": "chart", "title": "Lok Sabha election cycle",
            "help": f"Average calendar-year return by position in the election cycle (result years 1991, 1996, 1998, 1999, 2004, 2009, 2014, 2019, 2024). "
                    f"Only 6–9 years per bar; the differences are within chance (p = {ec['p']:.2f}).",
            "height": 260,
            "traces": [{"type": "bar", "x": lab, "y": [ec["means"][str(i)] for i in range(5)], "marker": {"color": "--s1"},
                        "text": [f"n={ec['counts'][str(i)]}" for i in range(5)], "textposition": "outside", "cliponaxis": False, "name": "Avg return"}],
            "layout": {"showlegend": False, "yaxis": {"ticksuffix": "%"}}}
    dc = y["decennial"]
    dec = {"kind": "chart", "title": "Year of the decade",
           "help": f"Average return by the last digit of the year. Only 3–4 years per bar, and years ending 8 and 9 are just 2008/2009-style shocks and rebounds "
                   f"(p = {dc['p']:.2f}). Not a usable pattern.",
           "height": 260,
           "traces": [{"type": "bar", "x": [f"…{i}" for i in range(10)], "y": [dc["means"][str(i)] for i in range(10)],
                       "marker": {"color": ["--pos" if dc["means"][str(i)] >= 0 else "--neg" for i in range(10)]}, "name": "Avg return"}],
           "layout": {"showlegend": False, "yaxis": {"ticksuffix": "%"}}}
    fy = y["fiscal_years"]
    fyc = {"kind": "chart", "title": "Fiscal years (April–March)",
           "help": f"Nifty return in each fiscal year. Year-after-year correlation {y['year_after_year']['corr']:+.2f} (p = {y['year_after_year']['p']:.2f}): "
                   f"after the best third of calendar years the next year averaged {y['year_after_year']['after_top_third']:+.0f}%, after the worst third "
                   f"{y['year_after_year']['after_bottom_third']:+.0f}%. A mild pull-back tendency, not a cycle. FY92 is the 1991–92 bubble.",
           "height": 280,
           "traces": [{"type": "bar", "x": list(fy), "y": list(fy.values()), "marker": {"color": ["--pos" if v >= 0 else "--neg" for v in fy.values()]}, "name": "Return"}],
           "layout": {"showlegend": False, "yaxis": {"ticksuffix": "%", "range": [-60, 110]}}}
    return {
        "id": "year", "title": "Year", "lead": "Across the year: seasonality, the Union Budget, the fiscal year, January, elections and decade years.",
        "shape": {"name": sh["name"], "ret_p": sh["returns"]["p_adj"], "vol_p": sh["volatility"]["p_adj"]},
        "panels": [seas, heat, stats, jan, elec, dec, fyc],
        "events": event_rows("year"),
    }


def summary():
    def find(scale, name):
        return next(t for t in C["events"][scale] if t["name"].startswith(name))
    tm, mo = find("month", "Turn of the month"), find("week", "Monday")
    bu = find("year", "Union Budget")
    ae = find("month", "Day after expiry, turn")
    return [
        {"v": "holds", "t": "Turn of the month",
         "d": f"Last trading day + first three: +{tm['returns']['in']:.2f}% a day vs +{tm['returns']['out']:.2f}% on other days. Both eras; survives with expiry days removed."},
        {"v": "holds", "t": "Mondays move more",
         "d": f"Average Monday move {mo['volatility']['in']:.2f}% vs {mo['volatility']['out']:.2f}% on other days, in both eras. It carries the weekend's news: a risk rhythm, not a direction."},
        {"v": "era", "t": "Weak Mondays, strong Wednesdays",
         "d": "Only in 1990–2007, under the old weekly settlement cycle. Gone since 2008."},
        {"v": "era", "t": "Budget-week volatility",
         "d": f"Moves around the Union Budget were {(bu['volatility']['in'] / bu['volatility']['out'] - 1) * 100:.0f}% bigger overall, but only before 2008. Budgets have become non-events for the index."},
        {"v": "hint", "t": "Day after monthly expiry",
         "d": f"Bigger moves (+{(ae['volatility']['in'] / ae['volatility']['out'] - 1) * 100:.0f}%) even outside turn-of-month days, but not significant after correction (adjusted p = {ae['volatility']['p_adj']:.2f})."},
        {"v": "no", "t": "Everything else",
         "d": "Month of year, Sell in May, December, April, quarter-end, results season, week of quarter, expiry day and week, weekly expiry, pre-Budget run-up, "
              "January barometer, election cycle, decade years."},
    ]


def main():
    px, r = load()
    data = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d"), "start": f"{r.index[0]:%d %b %Y}", "end": f"{r.index[-1]:%d %b %Y}", "days": int(len(r)),
            "expiries": C["expiry_info"], "summary": summary(), "verdict_labels": VLABEL,
            "sections": [week_section(r), month_section(r), quarter_section(r), year_section(r)]}
    OUT.mkdir(exist_ok=True)
    (OUT / "data.js").write_text("window.CAL = " + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";\n")
    print(f"→ {OUT / 'data.js'} ({(OUT / 'data.js').stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
