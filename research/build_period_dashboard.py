"""Build the standalone Period Patterns dashboard (period-patterns/data.js) from research/out/period_patterns.json.

    .venv/bin/python research/period_patterns.py
    .venv/bin/python research/build_period_dashboard.py
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT / "research" / "out" / "period_patterns.json").read_text())
OUT = ROOT / "period-patterns"
PER = ["week", "month", "quarter", "year"]
SHORT = {"NIFTY": "Nifty 50", "CASTROLIND.NS": "Castrol", "GULFOILLUB.NS": "Gulf Oil", "SYMPHONY.NS": "Symphony", "ARE&M.NS": "Amara Raja", "DCBBANK.NS": "DCB Bank"}


def f(x, nd=2, sign=True):
    if x is None:
        return "–"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def describe(t, lab):
    k = t["kind"]
    if k == "diff":
        return (f"Next {lab} averaged {f(t['in'])}% after this vs {f(t['out'])}% otherwise ({t['n_in']} cases); "
                f"it was up {t['up_in'] * 100:.0f}% of the time vs {t['up_out'] * 100:.0f}%.")
    if k == "corr" and t["group"] == "barometer":
        return (f"Correlation {f(t['value'])}. After an up start the rest averaged {f(t['in'])}%, after a down start {f(t['out'])}%; "
                f"same direction {t['same_dir'] * 100:.0f}% of the time.")
    if k == "corr":
        v = t["value"] or 0
        return f"Correlation {f(v)} between one {lab} and the next: {'slight momentum' if v > 0 else 'slight reversal'} (0 = none)."
    if k == "vr":
        v = t["value"]
        return (f"Variance ratio {v:.2f}. 1 = a random walk; above 1 = moves build on each other (trend), below 1 = they partly cancel out (mean reversion).")
    if k == "runs":
        return (f"{t['runs']} runs of ups and downs vs {t['expected']:.0f} expected for coin flips: "
                f"{'streakier' if t['value'] < 0 else 'choppier'} than chance.")
    if k == "groups":
        m = t["means"]
        i, j = int(np.nanargmax(m)), int(np.nanargmin(m))
        return f"Best: {t['labels'][i]} {f(m[i])}%; worst: {t['labels'][j]} {f(m[j])}% (average {lab} return)."
    return ""


def chart_for(t, eras):
    k = t["kind"]
    if k == "diff":
        return {"traces": [{"type": "bar", "x": ["After this", "Other " + "periods"], "y": [round(t["in"], 3), round(t["out"], 3)],
                            "marker": {"color": ["--brand", "--muted"]}, "text": [f"{t['up_in'] * 100:.0f}% up", f"{t['up_out'] * 100:.0f}% up"],
                            "textposition": "outside", "cliponaxis": False}],
                "layout": {"showlegend": False, "yaxis": {"ticksuffix": "%", "title": {"text": "avg next-period return"}}}, "height": 230}
    if k == "groups":
        tr = [{"type": "bar", "name": "All years", "x": t["labels"], "y": [round(v, 3) if v is not None else None for v in t["means"]],
               "error_y": {"type": "data", "array": [round(v, 3) if v is not None else None for v in t["se"]], "color": "--muted", "thickness": 1, "width": 3},
               "marker": {"color": "--brand"}}]
        for e, col in zip(eras, ["--s1", "--s2"]):
            if t.get(e) and t[e].get("means"):
                tr.append({"type": "scatter", "mode": "markers", "name": e, "x": t["labels"], "y": [round(v, 3) if v is not None else None for v in t[e]["means"]],
                           "marker": {"color": col, "size": 9, "symbol": "diamond"}})
        return {"traces": tr, "layout": {"yaxis": {"ticksuffix": "%", "title": {"text": "avg return"}}}, "height": 260}
    if k == "corr" and t.get("chart"):
        c = t["chart"]
        return {"traces": [{"type": "scatter", "mode": "markers", "x": [round(v, 2) if v is not None else None for v in c["x"]],
                            "y": [round(v, 2) if v is not None else None for v in c["y"]], "marker": {"color": "--brand", "size": 5, "opacity": 0.55},
                            "hovertemplate": "%{x:.1f}% → %{y:.1f}%<extra></extra>"}],
                "layout": {"showlegend": False, "xaxis": {"ticksuffix": "%", "title": {"text": "first / previous"}}, "yaxis": {"ticksuffix": "%", "title": {"text": "next / rest"}}},
                "height": 260}
    return None


def main():
    assets = []
    overview = []
    for aid, res in D.items():
        eras = res["eras"]
        A = {"id": aid, "name": res["name"], "short": SHORT.get(aid, res["name"]), "eras": eras, "start": res["start"], "end": res["end"], "periods": {}}
        ov = {"id": aid, "short": A["short"], "cells": {}}
        for pk in PER:
            P = res["periods"][pk]
            tests = []
            for t in P["tests"]:
                tt = {"name": t["name"], "group": t["group"], "verdict": t["verdict"], "p": t["p"], "p_adj": t["p_adj"],
                      "eras": [{"era": e, "p": (t.get(e) or {}).get("p")} for e in eras], "desc": describe(t, pk), "chart": chart_for(t, eras)}
                tests.append(tt)
            order = {"holds": 0, "era": 1, "hint": 2, "no": 3}
            tests.sort(key=lambda x: (order[x["verdict"]], x["p_adj"] if x["p_adj"] is not None else 1))
            v = P["series"]["v"]
            hist = np.histogram(v, bins=min(40, max(8, len(v) // 6)))
            A["periods"][pk] = {"n": P["n"], "first": P["first"], "last": P["last"], "up_share": P["up_share"], "mean": P["mean"], "median": P["median"], "sd": P["sd"],
                                "best": P["best"], "worst": P["worst"], "series": P["series"] if pk != "week" else None,
                                "hist": {"x": [round(float((a + b) / 2), 2) for a, b in zip(hist[1][:-1], hist[1][1:])], "y": hist[0].tolist()},
                                "tests": tests}
            ov["cells"][pk] = {"shown": [t["name"] for t in tests if t["verdict"] in ("holds", "era")],
                               "best": max((t["verdict"] for t in tests), key=lambda v: -order[v]) if tests else "no",
                               "up": P["up_share"], "n": P["n"]}
        assets.append(A)
        overview.append(ov)
    data = {"assets": assets, "overview": overview, "periods": PER,
            "labels": {"holds": "Holds up", "era": "One era only", "hint": "Weak hint", "no": "No pattern"}}
    OUT.mkdir(exist_ok=True)
    (OUT / "data.js").write_text("window.PP = " + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";\n")
    print(f"→ {OUT / 'data.js'} ({(OUT / 'data.js').stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
