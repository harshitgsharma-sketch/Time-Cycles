"""The New tests page (dashboard/lab.html) and the coming-events feed, built from research/out/*.json.

run.py calls write() after the ten areas. lab.html uses the same panel format as the area pages.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from cycles import page as P

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "out"
H, S, N, X = ("Holds up", "good"), ("Partly", "mixed"), ("No", "bad"), ("Not proven", "none")


def _j(name):
    return json.loads((OUT / f"{name}.json").read_text())


# (study, question, verdict, key number, write-up)
SCORECARD = [
    ("SEBI's rule changes", "Is the turn of the month separate from expiry?", S, "+11 bp/day, but only before 2013", "EXPIRY_EXPERIMENT"),
    ("SEBI's rule changes", "Do days 1–3 after expiry beat others, beyond the turn of the month?", X, "p 0.27", "EXPIRY_EXPERIMENT"),
    ("SEBI's rule changes", "Do weekly expiries move the next day?", N, "−0.9 bp, p 0.55", "EXPIRY_EXPERIMENT"),
    ("SEBI's rule changes", "Is expiry day itself wilder?", N, "variance ×0.97", "EXPIRY_EXPERIMENT"),
    ("Twins around the world", "Is the turn of the month global?", H, "27 of 28 markets; faded since 2013", "WORLD_TWINS"),
    ("Twins around the world", "Do other markets bounce after their own expiry?", N, "+1 bp, p 0.12", "WORLD_TWINS"),
    ("Twins around the world", "Does winter beat summer worldwide?", H, "+1.0% a month, 28 of 28 markets", "WORLD_TWINS"),
    ("Twins around the world", "Do markets share a 3–4 year cycle?", N, "p 0.20 against neighbouring lengths", "WORLD_TWINS"),
    ("Life cycle of effects", "Do timing effects fade?", H, "−0.22 SD a decade, p 0.002", "EFFECT_LIFECYCLE"),
    ("Life cycle of effects", "Is the Nifty's daily momentum dying?", H, "0.065 → 0.029", "EFFECT_LIFECYCLE"),
    ("Life cycle of effects", "Did effects break at known events?", N, "0 of 7 within six months", "EFFECT_LIFECYCLE"),
    ("Survivor stack", "Does the expiry window beat holding, before tax?", S, "Sharpe 0.82 vs 0.43; Holm 0.09", "SURVIVOR_STACK"),
    ("Survivor stack", "Does combining signals beat the best one?", N, "p 0.26", "SURVIVOR_STACK"),
    ("Survivor stack", "Does tax eat more than half the edge?", H, "18× vs 23× for holding", "SURVIVOR_STACK"),
    ("Survivor stack", "Does the best strategy survive counting 2,000 tests?", N, "deflated Sharpe 0.84, needs 0.95", "SURVIVOR_STACK"),
    ("Volatility calendar", "Do Budget, RBI and Fed days bring bigger moves?", H, "×3.1, ×1.3, ×1.3 variance", "VOL_CALENDAR"),
    ("Volatility calendar", "Does India VIX fall after events?", H, "−12.7% across Budgets", "VOL_CALENDAR"),
    ("Volatility calendar", "Does a calendar improve forecasts?", N, "p 0.56", "VOL_CALENDAR"),
    ("Fake gurus", "Does any scored creator beat luck?", N, "best: 90th percentile", "FAKE_GURUS"),
    ("Fake gurus", "Do mined astrology rules keep working?", N, "+21 points, then +1.7", "FAKE_GURUS"),
    ("Cycle Court", "Does the court avoid false alarms and find real effects?", H, "4% false alarms, 82–86% found", "CYCLE_COURT"),
    ("Cycle Court", "Does it repeat four known results?", N, "3 of 4: Diwali surprised us", "CYCLE_COURT"),
    ("Results season", "Do stocks drift after results?", S, "+1.5% over 60 days, p 0.03", "STOCKS_RESULTS"),
    ("Results season", "Is results week itself rewarded?", N, "p 0.70", "STOCKS_RESULTS"),
    ("Results season", "Do early reporters predict later ones?", N, "correlation −0.02", "STOCKS_RESULTS"),
    ("Results season", "Do single stocks have cycles?", N, "0 of 167 survive", "STOCKS_RESULTS"),
    ("Creator mood", "Is a bullish crowd of YouTubers a bad sign?", N, "wrong sign, p 0.53", "CREATOR_MOOD"),
    ("Creator mood", "Does disagreement come before volatility?", S, "p 0.03, Holm 0.10", "CREATOR_MOOD"),
]


def _smooth(y, k=5):
    y = np.array([np.nan if v is None else v for v in y], float)
    return [None if np.isfinite(y[max(0, i - k + 1):i + 1]).sum() < 3 else float(np.nanmean(y[max(0, i - k + 1):i + 1])) for i in range(len(y))]


def build() -> dict:
    pan = []
    w = _j("world_twins")
    m = sorted([x for x in w["markets"] if x.get("day1_bp") is not None], key=lambda x: x["day1_bp"])
    col = ["--accent" if x["name"].startswith("India") else "--muted@0.55" for x in m]
    pan.append(P.key(P.chart("The day after expiry: India against the world",
        "Extra return on the first day after each market's own monthly option expiry, allowing for the turn of the month (hundredths of a percent). "
        "India is the only market with a clear bounce. Most others slip.",
        [{"type": "bar", "orientation": "h", "x": [x["day1_bp"] for x in m], "y": [x["name"] for x in m], "marker": {"color": col}, "showlegend": False,
          "hovertemplate": "%{y}: %{x:.1f} bp<extra></extra>"}],
        {"xaxis": {"title": {"text": "Extra return that day, bp"}, "zeroline": True}}, height=520)))
    t = sorted(w["markets"], key=lambda x: x["tom_first_half"])
    pan.append(P.key(P.chart("The turn of the month is fading everywhere",
        "Extra daily return on the last trading day and first three of each month: each market's first half of history against 2013 onwards.",
        [{"type": "scatter", "mode": "markers", "name": "First half", "x": [x["tom_first_half"] for x in t], "y": [x["name"] for x in t], "marker": {"color": "--muted@0.8", "size": 9}},
         {"type": "scatter", "mode": "markers", "name": "Since 2013", "x": [x["tom_since_2013"] for x in t], "y": [x["name"] for x in t], "marker": {"color": "--accent", "size": 9}}],
        {"xaxis": {"title": {"text": "Extra return per day, bp"}, "zeroline": True, "zerolinecolor": "--muted"}}, height=640)))
    e = _j("effect_lifecycle")["yearly"]
    pan.append(P.key(P.chart("Indian timing effects are shrinking",
        "Trailing five-year average of each effect on the Sensex, in hundredths of a percent a day. The turn of the month ran near +30 until 2012, fell below zero by 2019 and has only partly come back. The day after expiry is larger but erratic: strongly negative in 2020 and 2021, positive again since.",
        [P.line([str(y) for y in e["year"]], _smooth(e["Turn of month"]), "Turn of the month", "--accent", 2.2),
         P.line([str(y) for y in e["year"]], _smooth(e["Day after expiry"]), "Day after expiry", "--accent-2", 2.2)],
        {"yaxis": {"title": {"text": "Extra return, bp"}, "zeroline": True, "zerolinecolor": "--muted"}})))
    s = _j("survivor_stack")["sensex"]["H4_4_tax"]["window"]
    pan.append(P.key(P.chart("What tax does to the best strategy",
        "How many times your money grew from June 2000, after trading costs. In the market only in the expiry window (23% of days), or holding throughout. The window pays short-term tax every year; holding pays once, at the end.",
        [P.bars(["Before tax", "After tax"], [s["pre_tax_strategy_x"], s["after_tax_strategy_x"]], "Expiry window only", "--accent", ["%.0f×" % s["pre_tax_strategy_x"], "%.0f×" % s["after_tax_strategy_x"]]),
         P.bars(["Before tax", "After tax"], [s["pre_tax_hold_x"], s["after_tax_hold_x"]], "Hold the Sensex", "--muted@0.7", ["%.0f×" % s["pre_tax_hold_x"], "%.0f×" % s["after_tax_hold_x"]])],
        {"yaxis": {"title": {"text": "Times your money"}, "range": [0, 42]}})))
    v = _j("vol_calendar")["sensex"]["H5_1"]
    names = {"Union Budget": "Budget", "RBI policy": "RBI<br>policy", "FOMC (next Indian day)": "Day after<br>Fed", "US CPI (next Indian day)": "Day after<br>US CPI",
             "US option expiry (next Indian day)": "After US<br>expiry", "NSE monthly expiry": "NSE<br>expiry"}
    ks = sorted(names, key=lambda k: -v[k]["variance_ratio"])
    good = {k: v[k]["verdict"] == "holds up" for k in ks}
    pan.append(P.key(P.chart("Which days bring bigger moves",
        "Actual variance against what a volatility model expected that morning (1 = as expected), with 95% ranges. Coloured bars hold up after correction. Election results (15×, five days) are off this scale.",
        [{"type": "bar", "x": [names[k] for k in ks], "y": [v[k]["variance_ratio"] for k in ks], "marker": {"color": ["--accent" if good[k] else "--muted@0.55" for k in ks]}, "showlegend": False,
          "error_y": {"type": "data", "symmetric": False, "array": [v[k]["vr_ci95"][1] - v[k]["variance_ratio"] for k in ks], "arrayminus": [v[k]["variance_ratio"] - v[k]["vr_ci95"][0] for k in ks], "color": "--muted", "thickness": 1.2},
          "hovertemplate": "%{x}: ×%{y:.2f}<extra></extra>"}],
        {"yaxis": {"title": {"text": "Variance, × expected"}}}, shapes=[P.hline(1)])))
    g = _j("fake_gurus")
    ex = g["H6_2"]["best_in_sample_examples"][:8][::-1]
    lab = [x["rule"].replace(" when ", "<br>when ") for x in ex]
    pan.append(P.key(P.chart("The best astrology rules, before and after",
        "The eight strongest of 9,872 rules found on 1997–2011, in hit-rate points above the usual rate, and how the same rules did afterwards. As a group, the top 1% fell from +21 points to +1.7, which searching scrambled data also gives.",
        [{"type": "bar", "orientation": "h", "name": "1997–2011 (found here)", "y": lab, "x": [x["in_sample_excess_pts"] for x in ex], "marker": {"color": "--muted@0.55"}},
         {"type": "bar", "orientation": "h", "name": "2012–2026 (tested here)", "y": lab, "x": [x["out_of_sample_excess_pts"] for x in ex], "marker": {"color": "--accent"}}],
        {"xaxis": {"title": {"text": "Hit rate above normal, points"}, "zeroline": True}, "legend": {"y": 1.01, "yanchor": "bottom"}, "margin": {"t": 48}}, height=490)))
    f = g["H6_3"]
    yrs = [2, 3, 5]
    pan.append(P.support(P.chart("How a zero-skill guru becomes famous",
        "Simulation: 1,000 people guess the Sensex's month at random. The ten best records after 2, 3 or 5 years look like skill. Their next calls are ordinary.",
        [P.bars([f"After {y} years" for y in yrs], [100 * f[f"famous_after_{y}y"]["record_at_fame"] for y in yrs], "Record that made them famous", "--muted@0.7"),
         P.bars([f"After {y} years" for y in yrs], [100 * f[f"famous_after_{y}y"]["hit_rate_after_fame"] for y in yrs], "Hit rate afterwards", "--accent")],
        {"yaxis": {"title": {"text": "Calls right, %"}, "range": [40, 80]}}, shapes=[P.hline(50)])))
    k = _j("stocks_results")["H9_1"]["path_pct"]
    cols = ["--bad", "--muted@0.5", "--muted@0.8", "--c4", "--accent"]
    lbl = ["Worst fifth of reactions", "2nd", "Middle", "4th", "Best fifth"]
    pan.append(P.support(P.chart("After results: do stocks keep drifting?",
        "Average return against the market over the 60 trading days after results, grouped by how the stock reacted on the day. 9,136 results, 2010–2025. Only today's index members, which flatters the top line.",
        [P.line(list(range(1, 61)), k[str(i)], lbl[i], cols[i], 2.2 if i in (0, 4) else 1.3) for i in range(5)],
        {"xaxis": {"title": {"text": "Trading days after results"}}, "yaxis": {"title": {"text": "Return against market, %"}, "zeroline": True, "zerolinecolor": "--muted"}})))
    c = _j("cycle_court")
    r = sorted(c["retrial"], key=lambda x: x["bound_bp"])
    pan.append(P.support(P.chart("How big could it hide?",
        "Earlier 'no' verdicts, re-tried. Dot: the measured effect. Line: the range the data still allows (95%). Wide lines are rare events, where even 29 years can't settle the question.",
        [{"type": "scatter", "mode": "markers", "x": [x["effect_bp"] for x in r], "y": [x["name"].split(" (")[0] for x in r], "showlegend": False,
          "marker": {"size": 8, "color": ["--good" if x["verdict"] == "holds up" else "--accent" for x in r]},
          "error_x": {"type": "data", "array": [1.96 * x["null_sd"] for x in r], "color": "--muted", "thickness": 1.4, "width": 0},
          "hovertemplate": "%{y}: %{x:.1f} bp<extra></extra>"}],
        {"xaxis": {"title": {"text": "Extra return per day, bp"}, "zeroline": True, "zerolinecolor": "--muted"}}, height=600, wide=True)))
    pan.append(P.support(P.table("Scorecard: every question asked",
        "Each question, and what would count as a yes, was written down before its test was run. 'Not proven' means the data can't rule out a useful effect. Full write-ups: the .md files in the repo's research/ folder.",
        ["Question", "Study", "Result", "Verdict"],
        [[q, st, num, {"pill": ver[0], "tone": ver[1]}] for st, q, ver, num, doc in SCORECARD], wide=True)))
    pan.append(P.method(P.note("How these tests were kept honest",
        "<ol><li><b>Written down first.</b> Every question, dataset, test and pass mark went into <code>research/PREREGISTRATION.md</code> before the results were seen, and the file was fingerprinted (SHA-256).</li>"
        "<li><b>Changes are listed.</b> Where a test had to change, the file says when, why, and what the first version showed.</li>"
        "<li><b>Fair comparisons.</b> Each effect is compared with data that keeps the market's own habits (storms cluster, months have structure) and breaks only the claimed link.</li>"
        "<li><b>Surprises don't count as findings.</b> Anything noticed along the way is called exploratory, and goes to the <a href=\"ledger.html\">forward ledger</a> to be tested on days that haven't happened yet.</li></ol>", wide=True)))
    n = lambda x: sum(v[2] is x for v in SCORECARD)  # noqa: E731
    return {"id": "lab", "title": "Ten new tests", "question": "Ten studies from December 2026, each written down before it was run.", "status": "mixed",
            "takeaway": "India's bounce on the day after expiry is the best lead: no other market shows it. The other timing effects are worldwide and fading, or gone once tax is paid.",
            "evidence": f"{len(SCORECARD)} questions: {n(H)} hold up, {n(S)} partly, {n(N)} don't, {n(X)} not proven.",
            "headline": "Across 29 stock markets, 9,250 company results, 7,270 video titles and 9,872 mined rules. The Cycle Court page lets you try your own claim, and the forward ledger records predictions before the fact.",
            "panels": pan}


LABELS = {"Union Budget": "Union Budget", "FOMC (next Indian day)": "Day after a Fed decision", "NSE monthly expiry": "Nifty monthly expiry",
          "US option expiry (next Indian day)": "First day after US option expiry", "RBI policy": "RBI policy", "Election results": "Election results"}


def upcoming() -> list[dict]:
    ver = {k: x["verdict"] for k, x in _j("vol_calendar")["sensex"]["H5_1"].items()}
    ratio = {k: x["variance_ratio"] for k, x in _j("vol_calendar")["sensex"]["H5_1"].items()}
    out = []
    for e in _j("vol_calendar")["storm_calendar"]:
        date, detail = e["date"], e["label"]
        if e["kind"] == "NSE monthly expiry":
            detail = "A day earlier if it's a holiday"
        if e["kind"] == "NSE monthly expiry" and date.endswith("-01-26"):  # Republic Day, market closed
            date, detail = date[:-2] + "25", "A day early: 26 January is a holiday"
        out.append({"date": date, "what": LABELS.get(e["kind"], e["kind"]), "detail": detail, "move": round(float(np.sqrt(ratio[e["kind"]])), 2), "verdict": {"holds up": "Holds up", "ruled out": "No extra"}.get(ver.get(e["kind"], "").split(" (")[0], "Not proven")})
    return out


def write() -> None:
    a = P._clean(build())
    (P.OUT_DIR / "lab.js").write_text("window.AREA = " + json.dumps(a, separators=(",", ":")) + ";\n")
    (P.OUT_DIR / "upcoming.js").write_text("window.UPCOMING = " + json.dumps(upcoming(), separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    write()
