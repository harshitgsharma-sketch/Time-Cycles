"""Build the Nifty deep-dive dashboard page (dashboard/data/nifty.js) from research/out/results.json
and the NSE data files. Run research/nifty_deep.py first.

    .venv/bin/python research/build_nifty_page.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from cycles import page as P  # noqa: E402
from cycles.stats import swings  # noqa: E402

R = json.loads((ROOT / "research" / "out" / "results.json").read_text())
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def tone_p(p, adj=None):
    a = adj if adj is not None else p
    return "good" if a < 0.05 else ("warn" if p < 0.05 else "bad")


def pfmt(p):
    return P.fmt_p(p).replace("p = ", "").replace("p ", "")


def load():
    px = pd.read_csv(ROOT / "data" / "nse" / "nifty50_close_daily.csv", index_col=0, parse_dates=True)["close"]
    m = pd.read_csv(ROOT / "data" / "nse" / "nifty50_monthly_valuation.csv", index_col=0, parse_dates=True)
    return px, m


# ------------------------------------------------------------------ panels

def now_panels(px, m):
    v = R["valuation"]["now"]
    r = np.log(px).diff().dropna()
    vol60 = r.rolling(60).std() * np.sqrt(250) * 100
    vol_pct = float((vol60.dropna() < vol60.iloc[-1]).mean())
    ma200 = px.rolling(200).mean()
    dd = px.iloc[-1] / px.cummax().iloc[-1] - 1
    tiles = P.tiles("Nifty 50 today", f"Close and readings on {px.index[-1]:%d %b %Y}. Percentiles compare with every day since 1999 (valuation) or 1990 (volatility).", [
        {"value": f"{px.iloc[-1]:,.0f}", "label": f"Nifty 50 close · {dd * 100:+.1f}% from its all-time high"},
        {"value": f"{v['pb']:.2f}", "label": f"P/B · {v['pb_percentile'] * 100:.0f}th percentile since 1999 (lower = cheaper)", "tone": "good" if v["pb_percentile"] < 0.4 else None},
        {"value": f"{v['pe']:.1f}", "label": f"P/E · {v['pe_percentile'] * 100:.0f}th percentile (consolidated earnings since Apr 2021)"},
        {"value": f"{v['dy']:.2f}%", "label": "dividend yield (higher has meant better 3-year returns)"},
        {"value": f"{vol60.iloc[-1]:.0f}%", "label": f"60-day volatility, annualised · {vol_pct * 100:.0f}th percentile since 1990"},
        {"value": "above" if px.iloc[-1] > ma200.iloc[-1] else "below", "label": f"the 200-day average ({ma200.iloc[-1]:,.0f}); above it daily moves have been smaller",
         "tone": "good" if px.iloc[-1] > ma200.iloc[-1] else "bad"},
    ], wide=True)
    ev = R["upcoming_events"]
    rows = [[pd.Timestamp(e["date"]).strftime("%d %b %Y"), e["body"].replace("-", " – ").title(),
             (e["detail"].capitalize() if "eclipse" in e["detail"] else e["event"] + (f" ({e['detail']})" if e["detail"] else ""))] for e in ev]
    events = P.table("Planetary dates ahead (Dec 2026 – Dec 2027)",
                     "Eclipses, retrograde and direct stations, sidereal sign changes of Jupiter, Saturn and Rahu, and aspects between the slow planets, "
                     "computed for 10:00 IST. Listed for reference only: none of these kinds of event moved the Nifty in 36 years of tests below.",
                     ["Date", "Body", "Event"], rows, wide=True)
    return [P.current(tiles), P.current(events)]


def scorecard():
    c = R["patterns"]["calendar"]
    hu = R["hurst_rerun"]["1990–2026 (full NSE history)"]["rows"]
    best = max(hu, key=lambda x: x["strength"])
    g = R["gann"]
    gmin = min(v["p_adj"] for k, v in g.items() if isinstance(v, dict))
    pl = R["planets"]
    pl_n = len(pl["returns"]) + len(pl["volatility"]) + len(pl["turns"])
    pl_pass = sum(v["p_adj"] < 0.05 for k in ("returns", "volatility", "turns") for v in pl[k].values())
    val = R["valuation"]
    rl = R["regular_lows"]["10% lows"]
    rows = [
        ["Hurst cycles (20 wk, 40 wk, 18 mo, 54 mo)", P.pill("Doesn't hold", "bad"), f"best {best['cycle']}: {best['strength']:.2f} vs fair bar {best['local_bar']:.2f}"],
        ["Market lows on a regular clock", P.pill("Doesn't hold", "bad"), f"lows less regular than random (spacing CV {rl['cv']:.2f} vs {rl['random_cv']:.2f})"],
        ["Gann: time counts, anniversaries, seasonal dates, Fibonacci time, Square of Nine", P.pill("Doesn't hold", "bad"), f"5 tests, best adjusted p = {gmin:.2f}"],
        ["Benner cycle years", P.pill("Doesn't hold", "bad"), "beat the average in 1 of 4 windows"],
        ["Moon, eclipses, retrogrades, planet signs, Jupiter–Saturn", P.pill("Doesn't hold", "bad"), f"{pl_n} tests, {pl_pass} survive correction"],
        ["Month of year · Sell in May · Diwali window", P.pill("Doesn't hold", "bad"),
         f"adjusted p {c['month_of_year']['p_adj']:.2f} · {c['sell_in_may']['p_adj']:.2f} · {c['diwali_window']['p_adj']:.2f}"],
        ["Day of week (Wednesday strong)", P.pill("Old era only", "warn"),
         f"1990–2007 p = {c['day_of_week']['1990–2007']['p']:.3f}; 2008–2026 p = {c['day_of_week']['2008–2026']['p']:.2f}"],
        ["Turn of the month (last day + first 3)", P.pill("Holds up", "good"),
         f"+{c['turn_of_month']['stat']:.3f}% a day vs other days; adjusted p = {c['turn_of_month']['p_adj']:.3f}; both halves"],
        ["Valuation (P/B, dividend yield) → next 3–5 years", P.pill("Holds, weakening", "warn"),
         f"P/B vs 5-yr return r = {val['5y']['pb']['corr']:.2f}; since 2012 {val['halves_3y']['starts 2012–2023']['pb']:.2f} (3-yr)"],
    ]
    return P.key(P.table("Scorecard: every idea tested on the Nifty",
                         "One row per idea, tested on NSE data from 1990 with corrections for running many tests. Green = holds up, amber = partly, red = doesn't.",
                         ["Idea", "Verdict", "Key number"], rows, wide=True))


def price_panel(px):
    w = px.resample("W-FRI").last().dropna()
    tp = swings(px, 0.20)
    shapes = []
    for (d0, k0, _), (d1, _, _) in zip(tp[:-1], tp[1:]):
        if k0 == "peak":
            shapes.append(P.vrect(f"{d0:%Y-%m-%d}", f"{d1:%Y-%m-%d}", "--bad@0.12"))
    t10 = swings(px, 0.10)
    lows = [(d, v) for d, k, v in t10 if k == "trough"]
    traces = [P.line(P.xs(w.index), P.ys(w.values, 1), "Nifty 50", "--ink", 1.1, hover="%{x|%d %b %Y}<br>%{y:,.0f}<extra></extra>"),
              P.points([f"{d:%Y-%m-%d}" for d, _ in lows], [round(v, 1) for _, v in lows], "Lows after 10% falls", "--accent", size=6),
              P.legend_swatch("Bear markets (20%+ falls)", "--bad@0.25")]
    s = R["patterns"]["bull_bear_summary"]
    return P.key(P.chart("36 years of the Nifty: bull and bear legs",
                         f"Weekly close, log scale. Red bands are the {s['bears']} falls of 20% or more (median {s['median_bear_loss']:.0f}% over {s['median_bear_months']:.0f} months); "
                         f"rises in between had a median of +{s['median_bull_gain']:.0f}% over {s['median_bull_months']:.0f} months. Dots: the 71 lows after 10% falls. "
                         "They bunch together rather than arriving on a schedule.",
                         traces, {"yaxis": {"type": "log", "tickvals": [300, 1000, 3000, 10000, 30000], "ticktext": ["300", "1,000", "3,000", "10,000", "30,000"]}, "legend": {"y": 1.12}}, shapes, wide=True, height=380))


def valuation_panel(m):
    tri = m["tri"].dropna()
    f5 = ((tri.shift(-60) / tri) ** (1 / 5) - 1) * 100
    d = pd.concat([m["pb"], f5.rename("f")], axis=1).dropna()
    early, late = d[d.index < "2012-01-01"], d[d.index >= "2012-01-01"]
    now_pb = R["valuation"]["now"]["pb"]
    hover = "%{text}<br>P/B %{x:.2f}<br>next 5 yrs %{y:.1f}%/yr<extra></extra>"
    t1 = P.points(P.ys(early["pb"], 2), P.ys(early["f"], 1), "Start 1999–2011", "--accent", size=6)
    t2 = P.points(P.ys(late["pb"], 2), P.ys(late["f"], 1), "Start 2012–2021", "--accent-2", size=6)
    for t, df in ((t1, early), (t2, late)):
        t["hovertemplate"] = hover
        t["customdata"] = None
        t["text"] = [f"{i:%b %Y}" for i in df.index]
        t["mode"] = "markers"
    v5 = R["valuation"]["5y"]
    return P.key(P.chart("Valuation is the signal that works, though less since 2012",
                         f"Each dot is a month: P/B at the start vs the Nifty's total return a year over the next 5 years. Correlation {v5['pb']['corr']:.2f} "
                         f"(95% range {v5['pb']['ci95'][0]:.2f} to {v5['pb']['ci95'][1]:.2f}). Only about 4½ separate 5-year periods, and the cheap 1999–2003 starts do much of the work. "
                         f"Dashed line: today's P/B {now_pb:.2f}.",
                         [t1, t2], {"xaxis": {"title": {"text": "P/B at start"}}, "yaxis": {"title": {"text": "next 5 years, % a year"}}},
                         [{"type": "line", "xref": "x", "yref": "paper", "x0": now_pb, "x1": now_pb, "y0": 0, "y1": 1,
                           "line": {"color": "--ink", "width": 1, "dash": "dash"}}], wide=True, height=380))


def tom_panel(px):
    r = np.log(px).diff().dropna() * 100
    ym = r.index.to_period("M")
    pos = pd.Series(range(len(r)), index=r.index).groupby(ym).rank(method="first")
    cnt = pd.Series(1, index=r.index).groupby(ym).transform("sum")
    back = pos - cnt - 1  # -1 = last day
    lab = np.where(pos <= 5, "+" + pos.astype(int).astype(str), np.where(back >= -5, back.astype(int).astype(str), "mid"))
    order = ["-5", "-4", "-3", "-2", "-1", "+1", "+2", "+3", "+4", "+5", "mid"]
    names = ["5th last", "4th last", "3rd last", "2nd last", "Last day", "Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Rest of month"]
    traces = []
    for h, msk, col in (("1990–2007", r.index < "2008-01-01", "--accent"), ("2008–2026", r.index >= "2008-01-01", "--accent-2")):
        g = pd.Series(r[msk].values, index=lab[msk]).groupby(level=0)
        mean, se = g.mean().reindex(order), g.sem().reindex(order)
        traces.append(P.bars(names, P.ys(mean.values, 3), h, col, err=P.ys(se.values, 3)))
    tm = R["patterns"]["calendar"]["turn_of_month"]
    shapes = [{"type": "rect", "xref": "x", "yref": "paper", "x0": 3.5, "x1": 7.5, "y0": 0, "y1": 1, "fillcolor": "--good@0.08", "line": {"width": 0}, "layer": "below"}]
    return P.key(P.chart("Turn of the month: the one calendar effect that survives",
                         f"Average daily return by trading day of the month, in each half of the sample (bars show ± one standard error). The shaded last day plus first three "
                         f"earn {tm['stat']:.3f}% a day more than other days (adjusted p = {tm['p_adj']:.3f}); {tm['1990–2007']['stat']:.3f}% in 1990–2007 and "
                         f"{tm['2008–2026']['stat']:.3f}% since. Likely month-end money flows, not a cycle.",
                         traces, {"yaxis": {"title": {"text": "% per day"}, "ticksuffix": "%"}}, shapes, wide=True, height=340))


def vol_panel(px):
    r = np.log(px).diff().dropna()
    v = (r.rolling(60).std() * np.sqrt(250) * 100).resample("W-FRI").last().dropna()
    vc = R["volatility_cycles"]
    pk = ", ".join(f"{p['weeks'] / 52.18:.1f} years ({p['ratio']:.2f})" for p in vc["peaks"][:2])
    cl = R["patterns"]["vol_clustering"]
    return P.key(P.chart("The real rhythm: storms bunch together",
                         f"60-day volatility, annualised. The size of today's move predicts tomorrow's (correlation {cl['lag 1']:.2f}) and still shows a year later ({cl['lag 250']:.2f}). "
                         f"The strongest volatility cycles, {pk}, come close to but miss the strict bar of {vc['strict_bar']:.2f}.",
                         [P.line(P.xs(v.index), P.ys(v.values, 1), "60-day volatility", "--accent-2", 1.2, fill="tozeroy", fillcolor="--accent-2@0.12")],
                         {"yaxis": {"ticksuffix": "%"}, "showlegend": False}, wide=True, height=280))


def hurst_panel():
    hr = R["hurst_rerun"]
    a, b = hr["2007–2026 (Yahoo span used so far)"]["rows"], hr["1990–2026 (full NSE history)"]["rows"]
    cyc = [x["cycle"] for x in b]
    traces = [P.bars(cyc, [x["strength"] for x in a], "2007–2026 (old tests)", "--muted"),
              P.bars(cyc, [x["strength"] for x in b], "1990–2026 (NSE data)", "--accent"),
              P.points(cyc, [x["local_bar"] for x in b], "Fair bar for a named cycle", "--bad", size=11, symbol="line-ew-open")]
    traces[-1]["marker"]["line"] = {"color": "--bad", "width": 3}
    return P.support(P.chart("Hurst cycles with twice the data and a fairer bar",
                             f"Strength = spectral power near each Hurst length ÷ the 95% band from random walks with the Nifty's own moves. Old tests used only 2007–2026 "
                             f"(Yahoo's start, though labelled 2000). With 1990–2026 strengths rise, but none reach even the fair bar built for cycles named in advance "
                             f"(red ticks); the stricter all-lengths bar is {b[0]['global_bar']:.2f}.",
                             traces, {"yaxis": {"title": {"text": "strength"}}}, height=320))


def gann_panel():
    g = R["gann"]
    lab = {"gann_time_counts": "Time counts (30…360 days, ±3)", "anniversaries": "Anniversaries (±7 days)",
           "equinox_solstice": "Equinox / solstice (±4 days)", "fibonacci_time": "Fibonacci time ratios (±5%)",
           "square_of_nine": "Square of Nine price levels"}
    rows = []
    for k, name in lab.items():
        v = g[k]
        fmt = (lambda x: f"{x:.3f}") if k == "square_of_nine" else (lambda x: f"{x * 100:.1f}%")
        rows.append([name, fmt(v["observed"]), fmt(v["random_median"]), P.pill(pfmt(v["p_one_sided"]), tone_p(v["p_one_sided"], v["p_adj"])), f"{v['p_adj']:.2f}"])
    return P.support(P.table("W.D. Gann's rules vs random price paths",
                             f"Measured on the {g['_turns']} turns of 10%+ swings. 'Random' = the same measure on 400 price paths rebuilt from the Nifty's own daily moves in 20-day blocks. "
                             "Square of Nine: distance from the nearest 45° level (0 = on it, 0.25 = random). Also checked at 5% and 20% swings: 1 of 15 tries "
                             "dips under 0.05, which is what chance gives.",
                             ["Rule", "Nifty", "Random", "p", "adjusted p"], rows, wide=True))


def planet_panels():
    pl = R["planets"]
    rows = []
    for k, v in pl["returns"].items():
        vv = pl["volatility"][k]
        rows.append([k, f"{v['in_minus_out']:+.1f}" if "in_minus_out" in v else "groups",
                     P.pill(pfmt(v["p"]), tone_p(v["p"], v["p_adj"])), P.pill(pfmt(vv["p"]), tone_p(vv["p"], vv["p_adj"])),
                     ("after year-month control: p " + pfmt(vv["year_month_adjusted"]["p"])) if "year_month_adjusted" in vv else
                     (("after year-month control: p " + pfmt(v["year_month_adjusted"]["p"])) if "year_month_adjusted" in v else "")])
    t = P.support(P.table("Sun, Moon and planets vs Nifty returns and volatility",
                          "Return column: % a year more (or less) while the condition holds. Each p compares with the planet's timeline slid out of step with the market "
                          "(keeps calm and stormy spells intact). None survive correction for 24 tests. The two amber near misses vanish once each year-month's own average is removed.",
                          ["Cycle", "Return gap %/yr", "Returns p", "Volatility p", "Check"], rows, wide=True))
    tn = pl["turns"]
    names = list(tn)
    ratio = [round(v["share_turns_within_5d"] / v["random_share"], 2) for v in tn.values()]
    c = P.chart("Do market turns land near planetary events?",
                "How often the 141 turns (10%+ swings) fall within 5 days of each kind of event, divided by how often they do when the events are slid to random dates. "
                "1 = what chance gives (dashed line). Nothing stands clearly above it; turns even avoid Mercury stations slightly.",
                [P.bars(names, ratio, "Nifty ÷ random", ["--accent" if x >= 1 else "--muted" for x in ratio], horizontal=True,
                        text=[f"{v['share_turns_within_5d'] * 100:.0f}% vs {v['random_share'] * 100:.0f}%" for v in tn.values()])],
                {"xaxis": {"title": {"text": "turns near events ÷ random"}, "range": [0, 1.9]}, "showlegend": False},
                [{"type": "line", "xref": "x", "yref": "paper", "x0": 1, "x1": 1, "y0": 0, "y1": 1, "line": {"color": "--ink", "width": 1, "dash": "dash"}}],
                wide=True, height=300)
    return [t, P.support(c)]


def calendar_panels():
    cal = R["patterns"]["calendar"]
    mo = cal["month_of_year"]["means_pct"]
    c1 = P.chart("Month of year and Sell in May",
                 f"Average monthly return, 1990–2026. The spread between months is what chance produces (adjusted p = {cal['month_of_year']['p_adj']:.2f}); "
                 f"winter minus summer is {cal['sell_in_may']['stat']:+.2f}% a month (p = {cal['sell_in_may']['p']:.2f}).",
                 [P.bars(MONTHS, [mo[str(i)] for i in range(1, 13)], "Avg monthly return", ["--accent-2" if i in (5, 6, 7, 8, 9, 10) else "--accent" for i in range(1, 13)])],
                 {"yaxis": {"ticksuffix": "%"}, "showlegend": False}, height=280)
    dw = cal["day_of_week"]["means_by_half"]
    days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    c2 = P.chart("Day of week: an effect from the old settlement era",
                 f"Average daily return by weekday. Wednesday led in 1990–2007 (p = {cal['day_of_week']['1990–2007']['p']:.3f}) under the weekly settlement cycle; "
                 f"since 2008 there is no weekday pattern (p = {cal['day_of_week']['2008–2026']['p']:.2f}).",
                 [P.bars(days, [dw["1990–2007"][d] for d in days], "1990–2007", "--accent"),
                  P.bars(days, [dw["2008–2026"][d] for d in days], "2008–2026", "--accent-2")],
                 {"yaxis": {"ticksuffix": "%"}}, height=280)
    er = cal["election_results"]
    yrs = ["1991", "1996", "1998", "1999", "2004", "2009", "2014", "2019", "2024"]
    c3 = P.chart("After general election results",
                 f"Nifty return over the 20 trading days after each Lok Sabha result. Average {er['avg_20d_after_pct']:+.1f}%, from −10% (2004) to +22% (2009). "
                 "Nine events: a description, not a test.",
                 [P.bars(yrs, er["after_each"], "20 days after", ["--good" if x > 0 else "--bad" for x in er["after_each"]])],
                 {"yaxis": {"ticksuffix": "%"}, "showlegend": False}, height=260)
    return [P.support(c1), P.support(c2), P.support(c3)]


def valuation_table():
    rows = []
    for h in ("1y", "3y", "5y", "7y"):
        v = R["valuation"][h]
        rows.append([h.replace("y", " yr"), f"{v['pe']['corr']:.2f}", f"{v['pb']['corr']:.2f} ({v['pb']['ci95'][0]:.2f} to {v['pb']['ci95'][1]:.2f})",
                     f"{v['dy']['corr']:+.2f}", f"{v['independent_periods']:.0f}"])
    q = R["valuation"]["5y"]["pe_quintiles"]
    o = R["valuation"]["oos_pb_percentile_vs_3y"]
    hv = R["valuation"]["halves_3y"]
    return P.support(P.table("Valuation vs the Nifty's later total return",
                             f"Correlation of starting valuation with the return a year over the next N years (P/B with its 95% block-bootstrap range). "
                             f"By starting P/E fifth, 5-year returns ran {', '.join(str(x['fwd_cagr_pct']) for x in q)}% a year (cheapest to dearest). "
                             f"No look-ahead check: ranking P/B only against its own past, the cheapest third earned {o['cheap_third_cagr']}% a year over 3 years vs "
                             f"{o['dear_third_cagr']}% for the dearest. Starts 1999–2011 vs 2012–2023 (3-yr): P/B {hv['starts 1999–2011']['pb']} vs {hv['starts 2012–2023']['pb']}, "
                             f"dividend yield {hv['starts 1999–2011']['dy']} vs {hv['starts 2012–2023']['dy']}.",
                             ["Horizon", "P/E", "P/B", "Dividend yield", "Separate periods"], rows))


def method_panels():
    audit = [
        ["Nifty tests used data 'from 2000'", "Yahoo's Nifty starts Sep 2007: 19 years, not 26. Replaced by NSE data from Jul 1990.", "Hurst strengths rise but stay far below any bar"],
        ["A named cycle must beat a bar built from all cycle lengths", "Too harsh for a cycle named in advance; built a local bar for each Hurst window", "Still none pass"],
        ["Cycles are fixed-length waves", "Tested the spacing of actual lows directly", "Lows are less regular than random: they cluster"],
        ["Cycles live in price", "Tested volatility too", "2.4- and 3.9-year near misses only"],
        ["Moon tests can use an average month", "Exact phases from an ephemeris, 36 years", "Still no effect"],
        ["A full-sample effect is real", "Every hit split into 1990–2007 and 2008–2026", "Wednesday and Jupiter–Saturn effects removed"],
        ["Slow-planet effects show day by day", "Removed each year-month's own average", "Saturn-retrograde calm vanished (p 0.64)"],
        ["Turning-point rules don't depend on the cut-off", "Gann rules rerun at 5%, 10%, 20% swings", "1 hit in 15 tries: chance"],
        ["Shuffling dates is a fair null for turning points", "Used block-bootstrapped price paths with the same swing rule", "Gann patterns appear as often in random paths"],
        ["Index P/E is one stable series", "NSE switched to consolidated earnings in Apr 2021", "Prefer P/B and dividend yield"],
    ]
    t = P.method(P.table("Assumptions we questioned", "What the earlier work assumed, how it was checked, and what changed.",
                         ["Assumption", "Check", "Result"], audit, wide=True))
    n = P.method(P.note("Data and method", """<p><b>Data:</b> NSE Indices (niftyindices.com) Nifty 50 daily closes 3 Jul 1990 – 27 Nov 2026 (8,852 days; NSE's back-calculated series before Nov 1995),
month-end P/E, P/B and dividend yield from Jan 1999, total return index from Jun 1999. Every series passed a checksum against the source page, and the closes match Yahoo's ^NSEI exactly from 2007.</p>
<p><b>Planets:</b> positions for 10:00 IST each day from PyEphem (VSOP87/ELP). Sidereal signs use the Lahiri ayanamsa, Rahu the mean node.
Eclipses come from the Sun, Moon and Earth's-shadow geometry at each new and full moon, penumbral lunar eclipses included, and match NASA's catalogue for 2016–2030. Before 26 Dec 2026 penumbral eclipses were missed; rerunning the eclipse tests with them changed no verdict.</p>
<p><b>Nulls:</b> condition tests slide the planet or calendar timeline against the returns (or shuffle labels for fixed-beat calendar labels).
Turning-point tests rebuild 400 price paths from the Nifty's own daily moves in 20-day blocks and apply the same 10% swing rule. Holm correction within each family.</p>
<p><b>Reproduce:</b> <code>research/ephemeris.py</code> → <code>research/nifty_deep.py</code> → <code>research/build_nifty_page.py</code>. Full write-up: <code>research/NIFTY_FINDINGS.md</code>.</p>""", wide=True))
    return [t, n]


def main():
    px, m = load()
    panels = (now_panels(px, m) + [scorecard(), price_panel(px), valuation_panel(m), tom_panel(px), vol_panel(px)]
              + [hurst_panel(), gann_panel()] + planet_panels() + calendar_panels() + [valuation_table()] + method_panels())
    tm = R["patterns"]["calendar"]["turn_of_month"]
    area = {
        "id": "nifty", "num": 11, "title": "Nifty deep dive",
        "question": "With 36 years of NSE data, do any time cycles, Gann rules or planetary cycles predict the Nifty 50?",
        "status": "mixed",
        "takeaway": "No clock-like cycle predicts the Nifty: not Hurst, not Gann, not the Moon or planets. What carries information is valuation "
                    "(cheap markets have paid more over the next few years, though less since 2012) and one small calendar effect, the turn of the month.",
        "evidence": f"0 of 4 Hurst cycles, 0 of 5 Gann rules and 0 of {len(R['planets']['returns']) * 2 + len(R['planets']['turns'])} planetary tests survive. "
                    f"Turn of month +{tm['stat']:.3f}%/day (adjusted p {tm['p_adj']:.3f}); P/B vs next 5-year return r = {R['valuation']['5y']['pb']['corr']:.2f}.",
        "headline": "Data: NSE daily closes 3 Jul 1990 – 27 Nov 2026 and month-end valuations from 1999. Assumptions questioned: data span (old tests started 2007, not 2000), "
                    "the strictness of the bar, fixed-length cycles, price vs volatility cycles, era-only effects, seasonal confounds for slow planets, swing cut-offs, "
                    "and the null for turning points. Results are robust to each change.",
        "sources": "NSE Indices historical data (niftyindices.com): Nifty 50 closes, P/E, P/B, dividend yield, total return index; planet positions from PyEphem.",
        "datasets": [{"name": "NSE Nifty 50 daily", "end": f"{px.index[-1]:%Y-%m-%d}"}, {"name": "NSE valuation (month-end)", "end": f"{m.index[-1]:%Y-%m-%d}"}],
        "panels": panels,
    }
    P.OUT_DIR.mkdir(parents=True, exist_ok=True)
    (P.OUT_DIR / "nifty.js").write_text("window.AREA = " + json.dumps(P._clean(area), separators=(",", ":")) + ";\n")
    print(f"{len(panels)} panels → dashboard/data/nifty.js")


if __name__ == "__main__":
    main()
