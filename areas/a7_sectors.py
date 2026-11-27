"""Area 7 · Sector rotation, commodity supercycles and the 18-year property cycle."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.stats import band_strength, group_test, holm, regularity_p, spectral_test, swings

SECTORS = {"XLB": "Materials", "XLE": "Energy", "XLF": "Financials", "XLI": "Industrials", "XLK": "Technology",
           "XLP": "Staples", "XLU": "Utilities", "XLV": "Health care", "XLY": "Discretionary"}
PHASES = ["Recovery", "Expansion", "Slowdown", "Contraction"]


def build():
    # ---- property: Shiller real US home prices since 1890 (annual)
    home = S.shiller_home_annual()["real_home"]
    res = spectral_test(np.log(home.values), "rw", n_sur=1000, min_period=4, seed=71)
    h18 = band_strength(res, 15, 21)
    hsw = swings(home, 0.15)
    hrows = [[k.title(), str(d), round(v, 1)] for d, k, v in hsw]
    h_peaks = [d for d, k, _ in hsw if k == "peak"]
    h_gaps = np.diff(h_peaks) if len(h_peaks) > 1 else np.array([])
    h_cv, h_preg = regularity_p(h_peaks) if len(h_peaks) >= 4 else (float("nan"), float("nan"))

    # ---- commodities: World Bank indices deflated by US CPI
    pk = S.pinksheet_indices()
    cpi = S.shiller_monthly()["cpi"]
    cols = {c: c for c in pk.columns}
    pick = {"Energy": next(c for c in cols if c.startswith("Energy")),
            "Non-energy": next(c for c in cols if c.startswith("Non-energy")),
            "Metals": next(c for c in cols if "Metals" in c and "Precious" not in c)}
    real = pk[list(pick.values())].div(cpi.reindex(pk.index), axis=0).dropna()
    real = real / real.iloc[0] * 100
    real.columns = list(pick.keys())
    csw = swings(real["Non-energy"], 0.4)
    res_c = spectral_test(np.log(real["Non-energy"].values), "rw", n_sur=800, min_period=12, seed=72)
    c_short = band_strength(res_c, 3 * 12, 7 * 12)
    crows = [[k.title(), d.strftime("%b %Y"), round(v, 0)] for d, k, v in csw]

    # ---- sector rotation by business-cycle phase (US industrial production)
    ip = S.oecd_ip_us()
    g = ip.pct_change(12) * 100
    dg = g.diff(3)
    phase = pd.Series(np.select([(g < 0) & (dg > 0), (g >= 0) & (dg > 0), (g >= 0) & (dg <= 0), (g < 0) & (dg <= 0)], PHASES, ""),
                      index=ip.index)
    spy = S.yahoo_monthly("SPY", start="1998-12-01")
    rows, heat, pvals = [], [], {}
    for t, name in SECTORS.items():
        px = S.yahoo_monthly(t, start="1998-12-01")
        ex = (px.pct_change() - spy.pct_change()).dropna() * 100
        # Production data for month m is published mid-month m+1, so the phase is usable from month m+2.
        ph = phase.shift(2).reindex(ex.index)
        df = pd.DataFrame({"ex": ex, "ph": ph}).dropna()
        df = df[df["ph"] != ""]
        means = df.groupby("ph")["ex"].mean().reindex(PHASES) * 12
        heat.append(P.ys(means.values, 1))
        pvals[name] = group_test(df["ex"].values, df["ph"].values, n=2000)
        rows.append([name] + [round(float(v), 1) for v in means.values] + [round(pvals[name], 3)])
    adj = dict(zip(pvals, holm(list(pvals.values()))))
    for r in rows:
        a = adj[r[0]]
        r.append(P.pill(f"{a:.2f}", "good" if a < 0.05 else ("warn" if pvals[r[0]] < 0.05 else "none")))
    n_raw = sum(p < 0.05 for p in pvals.values())
    n_sig = sum(a < 0.05 for a in adj.values())

    panels = [
        P.chart("Real US home prices since 1890", f"Shiller index, inflation-adjusted (log). Dots mark swings of 15% or more. Peaks came "
                f"{np.mean(h_gaps):.0f} ± {np.std(h_gaps):.0f} years apart ({', '.join(str(int(g)) for g in h_gaps)}); more even than random? p = {h_preg:.2f}.",
                [P.series_line(home, "Real home price", "--ink", width=1.4),
                 P.points([d for d, _, _ in hsw], [v for _, _, v in hsw], "Turning points", "--accent-2")],
                {"yaxis": {"type": "log"}}),
        P.spectrum_panel(res, "Is there an 18-year property cycle?",
                         f"Spectrum of real home prices vs random walks with the same momentum. Shaded: Hoyt's 15–21 year range. Strength there: {h18:.2f} (strict bar {res['family']:.2f}).",
                         scale=1, unit="years", bands=[(15, 21, "18-yr cycle")]),
        P.chart("Real commodity prices since 1960", "World Bank indices divided by US CPI (1960 = 100, log). Supercycle peaks: the 1970s and 2008–11.",
                [P.series_line(real["Energy"], "Energy", "--accent-2"), P.series_line(real["Non-energy"], "Non-energy", "--accent"),
                 P.series_line(real["Metals"], "Metals", "--c3")],
                {"yaxis": {"type": "log", "title": {"text": "real index"}}}, wide=True),
        P.table("Non-energy commodity supercycle swings", "Swings of 40%+ in real non-energy prices. Only two or three full supercycles since 1960, so this stays descriptive.",
                ["Turn", "Month", "Real index"], crows),
        {"kind": "chart", "title": "Sector returns by business-cycle phase",
         "help": "Average yearly return vs the S&P 500 (SPY) for each sector ETF, 1999–2023, by phase of US industrial production "
                 "(growth above/below zero, rising/falling). Blue = beat the market in that phase, orange = lagged.",
         "traces": [{"type": "heatmap", "z": heat, "x": PHASES, "y": list(SECTORS.values()), "colorscale": [[0, "--accent-2"], [0.5, "--card"], [1, "--accent"]],
                     "zmid": 0, "text": heat, "texttemplate": "%{text}", "showscale": False, "hovertemplate": "%{y} in %{x}: %{z}%/yr<extra></extra>"}],
         "layout": {"yaxis": {"autorange": "reversed"}, "showlegend": False, "margin": {"l": 100}}, "wide": False, "height": 340},
        P.table("Is sector rotation real?", f"Permutation test per sector: do its excess returns differ across phases? {n_raw} of 9 pass before correction "
                f"(about 0.45 expected by luck alone); {n_sig} of 9 after Holm correction for testing nine sectors.",
                ["Sector", "Recov.", "Expan.", "Slow.", "Contr.", "p", "Adj. p"], rows),
        P.spectrum_panel(res_c, "Short commodity cycles (3–7 years)?", f"Spectrum of real non-energy commodity prices vs random walks with the same momentum. "
                         f"Strength in the 3–7 year band: {c_short:.2f} (strict bar {res_c['family']:.2f}). Supercycles (20–30 yrs) are too long for 64 years of data.",
                         scale=12, unit="years", bands=[(3, 7, "3–7 yrs")]),
    ]
    status = "supported" if h18 > res["family"] or n_sig >= 3 else ("mixed" if h18 > 1 or n_sig >= 1 or c_short > res_c["family"] else "not supported")
    head = (f"The 18-year property cycle scores {h18:.2f} against a strict bar of {res['family']:.2f} in 133 years of US home prices "
            f"({'a genuine rhythm' if h18 > res['family'] else 'not distinguishable from noise' if h18 <= 1 else 'suggestive but not conclusive'}). "
            f"US home-price peaks came {np.mean(h_gaps):.0f} ± {np.std(h_gaps):.0f} years apart. Commodity supercycles are visible but too few to test. "
            f"Sector rotation by business-cycle phase: {n_raw} of 9 sectors pass before correction, <b>{n_sig} of 9</b> after correcting for nine tests.")
    for p_, r_ in zip(panels, ["support", "key", "support", "support", "support", "key", "support"]):
        P.role(p_, r_)
    min_p, min_adj = min(pvals.values()), min(adj.values())
    claims = [
        P.claim("a7-property", "An 18-year property cycle", "Not found in 133 years of US home prices.", f"Strength {h18:.2f} vs strict bar {res['family']:.2f}; "
                f"price peaks {np.mean(h_gaps):.0f} ± {np.std(h_gaps):.0f} years apart.", P.verdict_from_strength(h18, res["family"]), panels[1]["title"], (15, 21), "US",
                {"kind": "strength", "value": h18, "bar": res["family"]}),
        P.claim("a7-rotation", "Sectors rotate with the business cycle", "Not reliably: no sector passes after correcting for nine tests." if n_sig == 0
                else f"{n_sig} of 9 sectors pass.", f"{n_raw} of 9 sectors pass before correction, {n_sig} after (best adjusted {P.fmt_p(min_adj)}).",
                "supported" if n_sig >= 3 else ("mixed" if n_sig >= 1 else "not supported"), panels[5]["title"], None, "US", {"kind": "p", "value": min_p, "adj": min_adj}),
        P.claim("a7-commodity-short", "Commodity prices cycle every 3–7 years", "Not distinguishable from noise." if c_short <= 1 else
                ("Holds up." if c_short > res_c["family"] else "Hinted at, but below the strict bar."), f"Strength {c_short:.2f} vs strict bar {res_c['family']:.2f}.",
                P.verdict_from_strength(c_short, res_c["family"]), panels[6]["title"], (3, 7), "Global",
                {"kind": "strength", "value": c_short, "bar": res_c["family"]}),
        P.claim("a7-supercycle", "Commodity supercycles (20–30 years)", "Visible in charts, but only two or three since 1960: can't be tested.",
                "Real non-energy prices peaked in the 1970s and 2008–11.", "descriptive", panels[2]["title"], (20, 30), "Global"),
    ]
    now_items = []
    takeaway = "No 18-year property clock, no reliable sector rotation, and commodity supercycles are too few to test."
    evidence = (f"18-year cycle strength {h18:.2f} vs bar {res['family']:.2f}; sector rotation passes in {n_sig} of 9 sectors after correction; "
                f"3–7 year commodity cycle {c_short:.2f} vs bar {res_c['family']:.2f}.")
    return {"id": "a7", "num": 7, "title": "Sectors, commodities and property", "question": "Do sectors, commodities and real estate take turns in a repeating order?",
            "status": status, "headline": head,
            "sources": "Shiller US home prices and CPI (Yale); World Bank Pink Sheet commodity indices; SPDR sector ETFs via Yahoo Finance; OECD industrial production via DBnomics.",
            "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": claims, "now": now_items}
