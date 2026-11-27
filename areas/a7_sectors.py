"""Area 7 · Sector rotation, commodity supercycles and the 18-year property cycle."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.stats import band_strength, group_test, spectral_test, swings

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
    h_gaps = np.diff(h_peaks) if len(h_peaks) > 1 else []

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
        # Phase known at the start of the month (lag one month for publication delay).
        ph = phase.shift(1).reindex(ex.index)
        df = pd.DataFrame({"ex": ex, "ph": ph}).dropna()
        df = df[df["ph"] != ""]
        means = df.groupby("ph")["ex"].mean().reindex(PHASES) * 12
        heat.append(P.ys(means.values, 1))
        pvals[name] = group_test(df["ex"].values, df["ph"].values, n=2000)
        rows.append([name] + [round(float(v), 1) for v in means.values] +
                    [P.pill(f"{pvals[name]:.2f}", "good" if pvals[name] < 0.05 else "none")])
    n_sig = sum(p < 0.05 for p in pvals.values())

    panels = [
        P.chart("Real US home prices since 1890", "Shiller index, inflation-adjusted (log). Dots mark swings of 15% or more.",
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
                 "(growth above/below zero, rising/falling). Green = beat the market in that phase.",
         "traces": [{"type": "heatmap", "z": heat, "x": PHASES, "y": list(SECTORS.values()), "colorscale": [[0, "--bad"], [0.5, "--card"], [1, "--good"]],
                     "zmid": 0, "text": heat, "texttemplate": "%{text}", "showscale": False, "hovertemplate": "%{y} in %{x}: %{z}%/yr<extra></extra>"}],
         "layout": {"yaxis": {"autorange": "reversed"}, "showlegend": False, "margin": {"l": 100}}, "wide": False, "height": 340},
        P.table("Is sector rotation real?", f"Permutation test per sector: do its excess returns really differ across phases? {n_sig} of 9 sectors pass (p < 0.05).",
                ["Sector", "Recov.", "Expan.", "Slow.", "Contr.", "p"], rows),
    ]
    status = "supported" if h18 > res["family"] or n_sig >= 3 else ("mixed" if h18 > 1 or n_sig >= 1 else "not supported")
    head = (f"The 18-year property cycle scores {h18:.2f} against a strict bar of {res['family']:.2f} in 133 years of US home prices "
            f"({'a genuine rhythm' if h18 > res['family'] else 'not distinguishable from noise' if h18 <= 1 else 'suggestive but not conclusive'}). "
            f"Commodity supercycles are visible but too few to test. Sector rotation by business-cycle phase holds up in <b>{n_sig} of 9</b> sectors.")
    return {"id": "a7", "num": 7, "title": "Sectors, commodities and property", "question": "Do sectors, commodities and real estate take turns in a repeating order?",
            "status": status, "headline": head,
            "sources": "Shiller US home prices and CPI (Yale); World Bank Pink Sheet commodity indices; SPDR sector ETFs via Yahoo Finance; OECD industrial production via DBnomics.",
            "panels": panels}
