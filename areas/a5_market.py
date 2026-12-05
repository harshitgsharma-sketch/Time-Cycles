"""Area 5 · Market price-and-time cycles: Hurst cycles in the Nifty 50 and S&P 500, plus calendar tests.

Built on the shared page template. The cycle-lows chart has a dropdown to switch between
Hurst's nominal cycles; the market switch on the page filters Nifty vs S&P panels.
"""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.analysis import NOMINAL, analyze, spectrum, strongest_cycles, weekly_log

from . import a5_calendar

MARKETS = [("India", "Nifty 50", "^NSEI", "2000-01-01"), ("US", "S&P 500", "^GSPC", "2000-01-01")]


def _spec_res(close):
    """Spectrum in the shape cycles.page.spectrum_panel expects."""
    y = weekly_log(close).values
    spec = spectrum(y)
    peaks, _ = strongest_cycles(spec, max_period=len(y) / 3)
    fam = float(spec["family"][0])
    return {"period": spec["period"], "power": spec["power"], "band95": spec["band95"], "family": fam,
            "peaks": [{"period": p["period"], "ratio": p["ratio"], "beats_band": p["beats_band"], "beats_family": p["ratio"] > fam} for p in peaks]}


def _price_panel(res, market, name):
    """Price with lows for each Hurst cycle; a dropdown picks the cycle."""
    dates, close = res["dates"], res["close"]
    traces = [P.line(dates, close, name, "--ink", 1.1, hover="%{x|%d %b %Y}<br>%{y:,.0f}<extra></extra>")]
    default = 1  # 40-week
    shapes_by = []
    for i, c in enumerate(res["nominal"]):
        t = P.points(c["low_dates"], [close[j] for j in c["low_index"]], f"{c['label']} lows", "--accent", size=7)
        t["visible"] = i == default
        traces.append(t)
        shapes_by.append([P.vrect(c["next_from"], c["next_to"], "--accent-2@0.16")] if c.get("next_from") else [])
    buttons = []
    for i, c in enumerate(res["nominal"]):
        vis = [True] + [j == i for j in range(len(res["nominal"]))]
        buttons.append({"label": c["label"], "method": "update", "args": [{"visible": vis}, {"shapes": shapes_by[i]}]})
    layout = {"yaxis": {"type": "log", "tickformat": ",.0f"}, "showlegend": False,
              "updatemenus": [{"buttons": buttons, "active": default, "x": 0, "y": 1.18, "xanchor": "left", "yanchor": "top",
                               "bgcolor": "--card", "bordercolor": "--line", "font": {"color": "--ink", "size": 12}}],
              "margin": {"t": 40}}
    return P.chart(f"{name}: price and cycle lows",
                   "Weekly close (log scale). Pick a Hurst cycle from the menu: dots are lows spaced about one cycle apart; the orange band is where the next low "
                   "would fall if past spacing held.", traces, layout, shapes_by[default], wide=True, height=360)


def _market_panels(market, name, sym, start):
    close = S.yahoo_daily(sym, start=start)
    res = analyze(close, name)
    sp = _spec_res(close)
    bar = sp["family"]
    bt = res["backtest"]

    rows = []
    for c in res["nominal"]:
        v = c["strength"]
        tone = "good" if v > bar else ("warn" if v > 1 else "bad")
        rows.append([c["label"], P.pill(f"{v:.2f}", tone),
                     f"{c['median_gap']:.0f} ± {c['gap_sd']:.0f}w" if c.get("median_gap") else "–",
                     pd.Timestamp(c["last_low"]).strftime("%b %Y") if c.get("last_low") else "–",
                     (pd.Timestamp(c["next_from"]).strftime("%b %Y") + " – " + pd.Timestamp(c["next_to"]).strftime("%b %Y")) if c.get("next_from") else "–"])

    comp = res["composite"]
    panels = [
        P.key(_price_panel(res, market, name), market),
        P.key(P.spectrum_panel(sp, f"{name}: which cycle lengths beat noise?",
                               "Spectrum of weekly log prices vs random walks with the same weekly moves and momentum. Dashed lines: Hurst's standard cycles.",
                               scale=1, unit="weeks", marks=[(c["weeks"], c["label"]) for c in NOMINAL]), market),
        P.current(P.table(f"{name}: Hurst cycle status", f"Strength = best peak near each length ÷ noise band; strict bar {bar:.2f}. "
                          "Green clears the strict bar, amber the loose band only. The next-low window assumes past spacing repeats.",
                          ["Cycle", "Strength", "Spacing", "Last low", "Next low window"], rows), market),
        P.support(P.chart(f"{name}: combined projection",
                          f"Price with its trend removed, plus the {', '.join(f'{p:.0f}-week' for p in comp['periods'])} cycles added together and projected 52 weeks. "
                          f"They explain {comp['r2'] * 100:.1f}% of the movement.",
                          [P.line(comp["dates"], comp["detrended"], "Price vs trend", "--muted", 1),
                           P.line(comp["dates"], comp["fit"], "Cycle fit", "--accent", 2),
                           P.line(comp["future_dates"], comp["projection"], "Projection", "--accent-2", 2, dash="dash")],
                          {"yaxis": {"tickformat": "+.0%"}}, [P.vrect(comp["future_dates"][0], comp["future_dates"][-1], "--accent-2@0.07")]), market),
    ]
    if bt:
        s = bt["split_index"]
        xs_, ys_ = res["dates"][s:], res["close"][s:]
        panels.append(P.method(P.chart(f"{name}: did the cycles predict lows out of sample?",
                                       f"Cycles ({', '.join(f'{p:.0f}w' for p in bt['periods'])}) fitted up to {pd.Timestamp(res['dates'][s]):%b %Y}, then used to predict lows. "
                                       f"Caught {bt['hit_rate']:.0%} of actual lows vs {bt['random_hit_rate']:.0%} by chance ({P.fmt_p(bt['p_value'])}).",
                                       [P.line(xs_, ys_, name, "--ink", 1.1),
                                        P.points([xs_[i] for i in bt["actual_lows"]], [ys_[i] for i in bt["actual_lows"]], "Actual lows", "--accent"),
                                        P.legend_swatch("Predicted windows", "--accent-2@0.4")],
                                       {"yaxis": {"type": "log", "tickformat": ",.0f"}},
                                       [P.vrect(xs_[i], xs_[min(i + int(bt["tolerance_weeks"]) + 1, len(xs_) - 1)], "--accent-2@0.16") for i in bt["predicted_lows"]]),
                               market))

    claims = []
    for c in res["nominal"]:
        v = c["strength"]
        claims.append(P.claim(f"a5-{c['key']}-{market.lower()}", f"Hurst {c['label']} cycle ({name})",
                              "Not distinguishable from noise." if v <= 1 else ("Holds up." if v > bar else "Hinted at, but below the strict bar."),
                              f"Strength {v:.2f} vs strict bar {bar:.2f}; lows {c['median_gap']:.0f} ± {c['gap_sd']:.0f} weeks apart." if c.get("median_gap") else f"Strength {v:.2f}.",
                              P.verdict_from_strength(v, bar), panels[1]["title"], c["weeks"] / 52.18, market,
                              {"kind": "strength", "value": v, "bar": bar}))
    if bt:
        claims.append(P.claim(f"a5-oos-{market.lower()}", f"Cycle projections predict market lows ({name})", "No better than chance out of sample.",
                              f"Caught {bt['hit_rate']:.0%} of lows vs {bt['random_hit_rate']:.0%} by chance ({P.fmt_p(bt['p_value'])}).",
                              P.verdict_from_p(bt["p_value"]), panels[-1]["title"], None, market, {"kind": "p", "value": bt["p_value"]}))
    c40 = next(c for c in res["nominal"] if c["key"] == "40w")
    now = [P.now_item(f"{name}: next 40-week low window", f"{pd.Timestamp(c40['next_from']):%b %Y} – {pd.Timestamp(c40['next_to']):%b %Y}",
                      "If past spacing repeated. The 40-week cycle doesn't beat noise, so treat as illustration only.", "low", market)] if c40.get("next_from") else []
    return panels, claims, now, res


def build():
    panels, claims, now = [], [], []
    summary = {}
    for market, name, sym, start in MARKETS:
        p_, c_, n_, res = _market_panels(market, name, sym, start)
        panels += p_
        claims += c_
        now += n_
        summary[market] = (name, res)
    cal = a5_calendar.build()
    panels += cal["panels"]
    claims += cal["claims"]
    now += cal.get("now", [])

    hurst = [c for c in claims if c["id"].startswith("a5-") and ("w-" in c["id"] or "m-" in c["id"])]
    n_pass = sum(c["verdict"] == "supported" for c in hurst)
    n_loose = sum(c["verdict"] == "mixed" for c in hurst)
    cal_v = cal["status"]
    status = "supported" if n_pass or cal_v == "supported" else ("mixed" if n_loose or cal_v == "mixed" else "not supported")
    oos = [c for c in claims if c["id"].startswith("a5-oos")]
    takeaway = ("Stock markets don't bottom on a reliable clock: Hurst-style cycles don't clear the noise test in the Nifty or the S&P 500, "
                "and most calendar patterns (presidential cycle, Sell in May) don't survive correction. The closest to an exception is the US midterm-year window: strong since 1950 and after its 1968 publication, but a near miss once all eight calendar tests are corrected for.")
    evidence = (f"{n_pass} of {len(hurst)} Hurst cycle tests clear the strict bar ({n_loose} beat only the loose band); out-of-sample projections: "
                + "; ".join(c["evidence"] for c in oos) + ".")
    return {"id": "a5", "num": 5, "title": "Market cycles", "question": "Do stock indices bottom on regular Hurst-style cycles, or follow the calendar?",
            "status": status, "headline": evidence + " " + cal["headline"], "takeaway": takeaway, "evidence": evidence,
            "sources": "Nifty 50 and S&P 500 weekly closes via Yahoo Finance (2000/2007–now); Shiller real returns (Yale, 1871–2023).",
            "panels": panels, "claims": claims, "now": now}
