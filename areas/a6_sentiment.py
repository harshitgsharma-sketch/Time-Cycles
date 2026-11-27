"""Area 6 · Sentiment and crowd psychology: fear, greed, valuation."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.stats import group_test


def _vix_test(vix_sym, px_sym, start):
    vix = S.yahoo_daily(vix_sym, start=start).resample("ME").last()
    px = S.yahoo_daily(px_sym, start=start).resample("ME").last()
    df = pd.DataFrame({"vix": vix, "px": px}).dropna()
    df["fwd3"] = (df["px"].shift(-3) / df["px"] - 1) * 100
    df = df.dropna()
    df["q"] = pd.qcut(df["vix"], 5, labels=["Q1 calm", "Q2", "Q3", "Q4", "Q5 fear"])
    g = df.groupby("q", observed=True)["fwd3"]
    p = group_test(df["fwd3"].values, df["q"].astype(str).values)
    return g.mean(), g.sem(), g.count(), p, df


def build():
    us_m, us_e, us_n, us_p, us_df = _vix_test("^VIX", "^GSPC", "1990-01-01")
    in_m, in_e, in_n, in_p, in_df = _vix_test("^INDIAVIX", "^NSEI", "2008-01-01")

    sh = S.shiller_monthly()
    fwd10 = ((sh["real_tr"].shift(-120) / sh["real_tr"]) ** 0.1 - 1) * 100
    cape = pd.DataFrame({"cape": sh["cape"], "fwd10": fwd10}).dropna()
    r = float(np.corrcoef(np.log(cape["cape"]), cape["fwd10"])[0, 1])
    # Correlation using only every 10th year (non-overlapping) as a robustness check.
    sparse = cape[cape.index.month == 1].iloc[::10]
    r_sparse = float(np.corrcoef(np.log(sparse["cape"]), sparse["fwd10"])[0, 1])
    latest_cape = sh["cape"].dropna()

    # Fear–greed pendulum for the S&P 500: average percentile of trend, momentum and calm.
    spx = S.yahoo_daily("^GSPC", start="1990-01-01")
    vix = S.yahoo_daily("^VIX", start="1990-01-01")
    d = pd.DataFrame({"px": spx, "vix": vix}).dropna()
    d["trend"] = d["px"] / d["px"].rolling(200).mean() - 1
    d["mom"] = d["px"].pct_change(252)
    parts = pd.DataFrame({"trend": d["trend"].rank(pct=True), "mom": d["mom"].rank(pct=True), "calm": (-d["vix"]).rank(pct=True)})
    gauge = (parts.mean(axis=1) * 100).dropna()
    gauge_w = gauge.resample("W-FRI").last()
    now = float(gauge.iloc[-1])
    mood = "greed" if now > 70 else ("fear" if now < 30 else "neutral")

    def bar_panel(m, e, n, p, name):
        return P.chart(f"{name}: returns after calm vs fearful months",
                       f"Average next-3-month return by VIX level at month-end (quintiles, {int(n.sum())} months). "
                       f"Permutation p = {p:.3f}{' — differences are real' if p < 0.05 else ' — could be chance'}.",
                       [P.bars(list(m.index.astype(str)), P.ys(m.values, 2), "Avg 3-month return %",
                               ["--good" if v > m.mean() else "--muted" for v in m.values], err=P.ys(e.values, 2))],
                       {"yaxis": {"title": {"text": "% over next 3 months"}}, "showlegend": False})

    panels = [
        P.chart("S&P 500 fear–greed pendulum", "0 = extreme fear, 100 = extreme greed. Average historical percentile of: distance above the 200-day average, "
                "1-year momentum, and how calm the VIX is. Weekly, since 1991.",
                [P.series_line(gauge_w.dropna(), "Pendulum", "--accent", width=1.2)],
                {"yaxis": {"range": [0, 100], "title": {"text": "0 fear · 100 greed"}}},
                [P.hline(70, "--bad", "dash"), P.hline(30, "--good", "dash")], wide=True),
        bar_panel(us_m, us_e, us_n, us_p, "US (VIX, S&P 500)"),
        bar_panel(in_m, in_e, in_n, in_p, "India (India VIX, Nifty 50)"),
        P.chart("Valuation as slow sentiment: CAPE vs next 10 years",
                f"Each dot is a month since 1881: Shiller CAPE then vs the real total return over the following 10 years. Correlation {r:.2f} "
                f"(using only one non-overlapping point per decade: {r_sparse:.2f}). High prices relative to earnings have reliably meant lower future returns.",
                [{"type": "scatter", "mode": "markers", "x": P.ys(cape["cape"].values, 2), "y": P.ys(cape["fwd10"].values, 2),
                  "name": "Months", "marker": {"size": 4, "color": "--accent@0.35"},
                  "text": [d.strftime("%b %Y") for d in cape.index], "hovertemplate": "%{text}<br>CAPE %{x}<br>next 10y %{y:.1f}%/yr<extra></extra>"}],
                {"xaxis": {"type": "log", "title": {"text": "CAPE (log)"}}, "yaxis": {"title": {"text": "real return, % per year"}}, "showlegend": False}),
        P.tiles("Readings now", "Latest values.",
                [{"value": f"{now:.0f}", "label": f"S&P pendulum ({mood}) · {gauge.index[-1]:%d %b %Y}", "tone": "bad" if now > 70 else ("good" if now < 30 else None)},
                 {"value": f"{latest_cape.iloc[-1]:.1f}", "label": f"Shiller CAPE · {latest_cape.index[-1]:%b %Y} (last in dataset)",
                  "tone": "bad" if latest_cape.iloc[-1] > 30 else None},
                 {"value": f"{latest_cape.median():.1f}", "label": "CAPE long-run median"}]),
    ]
    supported = (r < -0.4) and (us_p < 0.05 or in_p < 0.05)
    status = "supported" if supported else ("mixed" if r < -0.4 or us_p < 0.05 or in_p < 0.05 else "not supported")
    def verdict(p, name):
        return f"{name} {'shows a real difference' if p < 0.05 else 'shows no reliable difference'} (p = {p:.2f})"
    best_q = us_m.idxmax()
    head = (f"Valuation swings are the strongest signal here: CAPE vs next-10-year real returns correlates at <b>{r:.2f}</b>. "
            f"For short-term fear, 3-month returns by VIX level: {verdict(us_p, 'the US')}, best after <b>{best_q}</b> months; "
            f"{verdict(in_p, 'India')}. The pendulum now reads <b>{now:.0f}</b> ({mood}).")
    return {"id": "a6", "num": 6, "title": "Sentiment and crowd psychology", "question": "Do fear and greed swing like a pendulum, and does it pay to lean against them?",
            "status": status, "headline": head,
            "sources": "Yahoo Finance (^VIX, ^INDIAVIX, ^GSPC, ^NSEI); Shiller CAPE and total returns (Yale, data to 2023).",
            "panels": panels}
