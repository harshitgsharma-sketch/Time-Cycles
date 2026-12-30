"""Build page specs (panels of Plotly traces, tables, tiles) and write them for the dashboard.

Colors are CSS token names ("--accent", "--c3"...), optionally with alpha ("--accent@0.2");
the page resolves them so charts follow light/dark mode.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .reference import NBER

OUT_DIR = Path(__file__).resolve().parent.parent / "dashboard" / "data"
SERIES_COLORS = ["--accent", "--accent-2", "--c3", "--c4", "--c5", "--c6"]


# ------------------------------------------------------------- data helpers

def xs(index):
    out = []
    for d in index:
        if isinstance(d, (pd.Timestamp, np.datetime64)):
            out.append(pd.Timestamp(d).strftime("%Y-%m-%d"))
        else:
            out.append(d.item() if hasattr(d, "item") else d)
    return out


def ys(values, nd=4):
    return [None if v is None or not np.isfinite(v) else round(float(v), nd) for v in np.asarray(values, dtype=float)]


# ------------------------------------------------------------------ traces

def line(x, y, name, color="--accent", width=1.6, dash=None, axis=None, fill=None, fillcolor=None, hover=None, legend=True):
    t = {"type": "scatter", "mode": "lines", "x": x, "y": y, "name": name,
         "line": {"color": color, "width": width}, "showlegend": legend}
    if dash:
        t["line"]["dash"] = dash
    if axis:
        t["yaxis"] = axis
    if fill:
        t["fill"] = fill
        t["fillcolor"] = fillcolor or color + "@0.15"
    if hover:
        t["hovertemplate"] = hover
    return t


def series_line(s: pd.Series, name, color="--accent", **kw):
    return line(xs(s.index), ys(s.values), name, color, **kw)


def points(x, y, name, color="--accent", size=8, symbol="circle", text=None, axis=None):
    t = {"type": "scatter", "mode": "markers" + ("+text" if text else ""), "x": x, "y": y, "name": name,
         "marker": {"color": color, "size": size, "symbol": symbol, "line": {"color": "--card", "width": 1.2}}}
    if text:
        t["text"], t["textposition"], t["textfont"] = text, "top center", {"color": "--ink", "size": 11}
    if axis:
        t["yaxis"] = axis
    return t


def bars(x, y, name, color="--accent", text=None, horizontal=False, err=None):
    t = {"type": "bar", "x": y if horizontal else x, "y": x if horizontal else y, "name": name,
         "marker": {"color": color}, "orientation": "h" if horizontal else "v"}
    if text:
        t["text"], t["textposition"], t["cliponaxis"] = text, "outside", False
    if err is not None:
        t["error_" + ("x" if horizontal else "y")] = {"type": "data", "array": err, "color": "--muted", "thickness": 1}
    return t


def legend_swatch(name, color):
    """Legend-only entry for shaded regions."""
    return {"type": "scatter", "mode": "markers", "x": [None], "y": [None], "name": name,
            "marker": {"symbol": "square", "size": 12, "color": color}}


# ------------------------------------------------------------------ shapes

def vrect(x0, x1, color="--muted@0.15"):
    return {"type": "rect", "xref": "x", "yref": "paper", "x0": x0, "x1": x1, "y0": 0, "y1": 1,
            "fillcolor": color, "line": {"width": 0}, "layer": "below"}


def vline(x, color="--muted", dash="dot"):
    return {"type": "line", "xref": "x", "yref": "paper", "x0": x, "x1": x, "y0": 0, "y1": 1,
            "line": {"color": color, "width": 1, "dash": dash}}


def hline(y, color="--muted", dash="dot", axis="y"):
    return {"type": "line", "xref": "paper", "yref": axis, "x0": 0, "x1": 1, "y0": y, "y1": y,
            "line": {"color": color, "width": 1, "dash": dash}}


def recessions(start="1850-01-01", end="2100-01-01"):
    out = []
    for pk, tr in NBER:
        if pd.Timestamp(tr) >= pd.Timestamp(start) and pd.Timestamp(pk) <= pd.Timestamp(end):
            out.append(vrect(pk + "-01", tr + "-28", "--muted@0.18"))
    return out


# ------------------------------------------------------------------ panels

def chart(title, help, traces, layout=None, shapes=None, wide=False, height=320, annotations=None):
    lay = dict(layout or {})
    if shapes:
        lay["shapes"] = shapes
    if annotations:
        lay["annotations"] = annotations
    return {"kind": "chart", "title": title, "help": help, "traces": traces, "layout": lay, "wide": wide, "height": height}


def table(title, help, columns, rows, wide=False):
    return {"kind": "table", "title": title, "help": help, "columns": columns, "rows": rows, "wide": wide}


def tiles(title, help, items, wide=False):
    """items: [{"value": "42%", "label": "...", "tone": "good"|"bad"|None}]"""
    return {"kind": "tiles", "title": title, "help": help, "items": items, "wide": wide}


def note(title, html, wide=False):
    return {"kind": "note", "title": title, "html": html, "wide": wide}


def pill(text, tone):
    return {"pill": text, "tone": tone}


def spectrum_panel(res, title, help, scale=1.0, unit="years", bands=(), marks=(), wide=False):
    """Spectrum vs noise. scale converts samples to display units (e.g. 12 for months->years)."""
    per = res["period"] / scale
    order = np.argsort(per)
    per, power, band = per[order], res["power"][order], res["band95"][order]
    fam = res["family"]
    traces = [
        line(ys(per, 3), ys(band, 8), "Noise (95%)", "--muted", width=1, dash="dot", fill="tozeroy", fillcolor="--muted@0.14"),
        line(ys(per, 3), ys(band * fam, 8), "Strict bar", "--bad", width=1, dash="dash"),
        line(ys(per, 3), ys(power, 8), "Actual", "--accent", width=1.8),
    ]
    pk = res["peaks"]
    if pk:
        px = [p["period"] / scale for p in pk]
        py = [float(np.interp(p["period"] / scale, per, power)) for p in pk]
        colors = ["--good" if p["beats_family"] else ("--accent-2" if p["beats_band"] else "--muted") for p in pk]
        traces.append({"type": "scatter", "mode": "markers+text", "x": ys(px, 3), "y": ys(py, 8), "name": "Top peaks",
                       "text": [f"{v:.1f}" if v < 10 else f"{v:.0f}" for v in px], "textposition": "top center",
                       "textfont": {"color": "--ink", "size": 11}, "marker": {"size": 8, "color": colors}, "hoverinfo": "skip"})
    shapes = [{"type": "rect", "xref": "x", "yref": "paper", "x0": lo, "x1": hi, "y0": 0, "y1": 1,
               "fillcolor": "--accent-2@0.08", "line": {"width": 0}, "layer": "below"} for lo, hi, _ in bands]
    shapes += [vline(m, "--line", "dash") for m, _ in marks]
    ann = [{"x": math.log10((lo * hi) ** 0.5), "y": 1, "xref": "x", "yref": "paper", "text": lab, "showarrow": False,
            "yanchor": "top", "font": {"size": 10, "color": "--muted"}} for lo, hi, lab in bands]
    ann += [{"x": math.log10(m), "y": 0, "xref": "x", "yref": "paper", "text": lab, "showarrow": False,
             "yanchor": "bottom", "font": {"size": 10, "color": "--muted"}} for m, lab in marks]
    nice = [v for v in (0.25, 0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30, 40, 60, 80, 100, 150, 250, 400, 600, 1000)
            if per.min() <= v <= per.max()]
    # Label the lines directly at the short-cycle (right-hand) end instead of using a legend.
    for val, lab, col in ((band[0], "noise band", "--muted"), (band[0] * fam, "strict bar", "--bad")):
        if val > 0:
            ann.append({"x": math.log10(per[0]), "y": math.log10(val), "xref": "x", "yref": "y", "text": lab, "showarrow": False,
                        "xanchor": "right", "yanchor": "bottom", "font": {"size": 10, "color": col}})
    layout = {"xaxis": {"type": "log", "title": {"text": f"cycle length ({unit})"}, "autorange": "reversed",
                        "tickvals": nice, "ticktext": [f"{v:g}" for v in nice]},
              "yaxis": {"type": "log", "showticklabels": False, "title": {"text": "strength"}}, "showlegend": False}
    return chart(title, help, traces, layout, shapes, wide=wide, annotations=ann)


def peak_text(res, scale=1.0, unit="years"):
    good = [p for p in res["peaks"] if p["beats_family"]]
    ok = [p for p in res["peaks"] if p["beats_band"] and not p["beats_family"]]
    f = lambda p: f"{p['period'] / scale:.1f} {unit}" if p["period"] / scale < 10 else f"{p['period'] / scale:.0f} {unit}"
    parts = []
    if good:
        parts.append("clears the strict bar: " + ", ".join(f(p) for p in good))
    if ok:
        parts.append("only beats the looser per-length band: " + ", ".join(f(p) for p in ok))
    return "; ".join(parts) if parts else "nothing beats noise"


# ----------------------------------------------------- roles, claims, now

def role(panel, r, market=None):
    """Tag a panel's place in the page: 'now', 'key' (the chart that settles it), 'support', 'method'.
    market: 'India' / 'US' / None (global) for the market switch."""
    panel["role"] = r
    if market:
        panel["market"] = market
    return panel


def key(p, market=None): return role(p, "key", market)
def support(p, market=None): return role(p, "support", market)
def method(p, market=None): return role(p, "method", market)
def current(p, market=None): return role(p, "now", market)


def fmt_p(p):
    if p is None or not np.isfinite(p):
        return "p n/a"
    return "p < 0.001" if p < 0.001 else (f"p = {p:.3f}" if p < 0.01 else f"p = {p:.2f}")


def verdict_from_strength(v, bar):
    if not np.isfinite(v):
        return "descriptive"
    return "supported" if v > bar else ("mixed" if v > 1 else "not supported")


def verdict_from_p(p, adj=None):
    a = adj if adj is not None else p
    return "supported" if a < 0.05 else ("mixed" if p < 0.05 else "not supported")


def claim(cid, claim_text, takeaway, evidence, verdict, panel=None, period=None, market="Global", metric=None):
    """One tested (or untestable) claim.

    period: typical cycle length in years (number or (lo, hi)); None if the claim isn't about a cycle length.
    metric: {"kind": "strength", "value", "bar"} | {"kind": "p", "value", "adj"} | {"kind": "auroc", "value"} |
            {"kind": "corr", "value", "lo", "hi"} — drives the evidence meter.
    """
    return {"id": cid, "claim": claim_text, "takeaway": takeaway, "evidence": evidence, "verdict": verdict,
            "panel": panel, "period": period, "market": market, "metric": metric}


def now_item(label, value, note, trust, market="Global", tone=None):
    """A current reading for the Now page. trust: 'high' | 'medium' | 'low' (how much the evidence backs acting on it)."""
    return {"label": label, "value": value, "note": note, "trust": trust, "market": market, "tone": tone}


def slug(text):
    return "".join(c if c.isalnum() else "-" for c in text.lower()).strip("-")[:60]


# ------------------------------------------------------------------- write

def _short(x: float):
    """Exported numbers keep 6 significant digits (2 decimals at 100,000 and above): enough for any chart or table,
    and it trims the page data the browser downloads (T10)."""
    if not math.isfinite(x):
        return None
    if x == 0 or abs(x) >= 1e5:
        return round(x, 2)
    return float(f"{x:.6g}")


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return _short(float(o))
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m-%d")
    return o


def write_area(area: dict):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"{area['id']}.js").write_text("window.AREA = " + json.dumps(_clean(area), separators=(",", ":")) + ";\n")


def write_hub(cards: list, generated: str, claims=(), now=(), history=()):
    """Site-wide index: area cards, every claim, current readings and the findings history (loaded on every page)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = {"generated": generated, "areas": cards, "claims": list(claims), "now": list(now), "history": list(history)}
    (OUT_DIR / "hub.js").write_text("window.HUB = " + json.dumps(_clean(data), separators=(",", ":")) + ";\n")
