"""Area 6 · Sentiment and crowd psychology: fear, greed, valuation.

No look-ahead: every percentile is computed from data available at the time (expanding window,
3-year warm-up). Return tests use non-overlapping quarters.
"""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.stats import group_test

BINS = [0, 0.2, 0.4, 0.6, 0.8, 1.0001]
LABELS = ["0–20 calm", "20–40", "40–60", "60–80", "80–100 fear"]


def _past_pct(s: pd.Series, warmup: int) -> pd.Series:
    """Percentile of each value among all values up to that date (no future data)."""
    pct = s.expanding(min_periods=warmup).rank(pct=True)
    return pct


def _quarterly_test(signal_pct: pd.Series, price: pd.Series, labels):
    """Bucket a past-only percentile at each quarter-end and compare next-quarter returns."""
    df = pd.DataFrame({"sig": signal_pct.resample("QE").last(), "px": price.resample("QE").last()}).dropna()
    df["fwd"] = (df["px"].shift(-1) / df["px"] - 1) * 100
    df = df.dropna()
    df["b"] = pd.cut(df["sig"], BINS, labels=labels, right=False)
    g = df.groupby("b", observed=False)["fwd"]
    p = group_test(df["fwd"].values, df["b"].astype(str).values, n=5000)
    return g.mean().reindex(labels), g.sem().reindex(labels), int(len(df)), p


def build():
    spx = S.yahoo_daily("^GSPC", start="1990-01-01")
    vix = S.yahoo_daily("^VIX", start="1990-01-01")
    nifty = S.yahoo_daily("^NSEI", start="2007-09-01")
    ivix = S.yahoo_daily("^INDIAVIX", start="2008-01-01")

    us_m, us_e, us_n, us_p = _quarterly_test(_past_pct(vix, 750), spx, LABELS)
    in_m, in_e, in_n, in_p = _quarterly_test(_past_pct(ivix, 750), nifty, LABELS)

    # Pendulum: average past-only percentile of trend, momentum and calm (inverted VIX).
    d = pd.DataFrame({"px": spx, "vix": vix}).dropna()
    d["trend"] = d["px"] / d["px"].rolling(200).mean() - 1
    d["mom"] = d["px"].pct_change(252)
    parts = pd.DataFrame({k: _past_pct(v, 750) for k, v in
                          {"trend": d["trend"].dropna(), "mom": d["mom"].dropna(), "calm": -d["vix"]}.items()})
    gauge = (parts.mean(axis=1, skipna=False) * 100).dropna()
    gauge_w = gauge.resample("W-FRI").last().dropna()
    now = float(gauge.iloc[-1])
    mood = "greed" if now > 70 else ("fear" if now < 30 else "neutral")
    pend_labels = ["0–20 fear", "20–40", "40–60", "60–80", "80–100 greed"]
    pg_m, pg_e, pg_n, pg_p = _quarterly_test(gauge / 100, spx, pend_labels)

    # CAPE vs next 10 years (Shiller), with fitted line and implied return now.
    sh = S.shiller_monthly()
    fwd10 = ((sh["real_tr"].shift(-120) / sh["real_tr"]) ** 0.1 - 1) * 100
    cape = pd.DataFrame({"cape": sh["cape"], "fwd10": fwd10}).dropna()
    x = np.log(cape["cape"].values)
    r = float(np.corrcoef(x, cape["fwd10"])[0, 1])
    slope, icpt = np.polyfit(x, cape["fwd10"].values, 1)
    sparse = cape[cape.index.month == 1].iloc[::10]
    r_sparse = float(np.corrcoef(np.log(sparse["cape"]), sparse["fwd10"])[0, 1])
    latest_cape = sh["cape"].dropna()
    implied = slope * np.log(latest_cape.iloc[-1]) + icpt
    resid_sd = float(np.std(cape["fwd10"].values - (slope * x + icpt)))
    xs_line = np.linspace(cape["cape"].min(), cape["cape"].max(), 50)

    def bar_panel(m, e, n, p, name, labels):
        return P.chart(name, f"Average next-quarter return by percentile bucket at quarter-end ({n} non-overlapping quarters; percentiles use only past data). "
                       f"Permutation p = {p:.3f}{' — differences are real' if p < 0.05 else ' — could be chance'}.",
                       [P.bars(labels, P.ys(m.values, 2), "Avg next-quarter return %",
                               ["--accent" if v > np.nanmean(m.values) else "--muted" for v in m.values], err=P.ys(e.values, 2))],
                       {"yaxis": {"title": {"text": "% next quarter"}}, "showlegend": False})

    panels = [
        P.chart("S&P 500 fear–greed pendulum", "0 = extreme fear, 100 = extreme greed: the average past-only percentile of distance above the 200-day average, "
                "1-year momentum and VIX calm. Weekly since 1994. The dot marks today.",
                [P.series_line(gauge_w, "Pendulum", "--accent", width=1.2),
                 P.points([gauge.index[-1].strftime("%Y-%m-%d")], [round(now, 1)], "Now", "--accent-2", size=11)],
                {"yaxis": {"range": [0, 100], "title": {"text": "0 fear · 100 greed"}}},
                [P.hline(70, "--bad", "dash"), P.hline(30, "--good", "dash")], wide=True),
        bar_panel(pg_m, pg_e, pg_n, pg_p, "Does the pendulum predict? (S&P 500)", pend_labels),
        bar_panel(us_m, us_e, us_n, us_p, "US: returns after calm vs fearful quarters (VIX)", LABELS),
        bar_panel(in_m, in_e, in_n, in_p, "India: returns after calm vs fearful quarters (India VIX)", LABELS),
        P.chart("Valuation as slow sentiment: CAPE vs next 10 years",
                f"Each dot is a month since 1881: Shiller CAPE then vs the real total return over the next 10 years. Correlation {r:.2f} "
                f"(one non-overlapping point per decade: {r_sparse:.2f}). Line: fitted relationship.",
                [{"type": "scatter", "mode": "markers", "x": P.ys(cape["cape"].values, 2), "y": P.ys(cape["fwd10"].values, 2),
                  "name": "Months", "marker": {"size": 4, "color": "--accent@0.35"},
                  "text": [d.strftime("%b %Y") for d in cape.index], "hovertemplate": "%{text}<br>CAPE %{x}<br>next 10y %{y:.1f}%/yr<extra></extra>"},
                 P.line(P.ys(xs_line, 2), P.ys(slope * np.log(xs_line) + icpt, 2), "Fit", "--bad", 2),
                 P.points([round(float(latest_cape.iloc[-1]), 1)], [round(float(implied), 1)], f"Latest CAPE ({latest_cape.index[-1]:%b %Y})", "--accent-2", size=12)],
                {"xaxis": {"type": "log", "title": {"text": "CAPE (log)"}}, "yaxis": {"title": {"text": "real return, % per year"}}}),
        P.tiles("Readings now", "Latest values. The CAPE-implied return is the fitted line at the latest CAPE; ± is one typical miss.",
                [{"value": f"{now:.0f}", "label": f"S&P pendulum ({mood}) · {gauge.index[-1]:%d %b %Y}", "tone": "bad" if now > 70 else ("good" if now < 30 else None)},
                 {"value": f"{latest_cape.iloc[-1]:.1f}", "label": f"Shiller CAPE · {latest_cape.index[-1]:%b %Y} (last in dataset)", "tone": "bad" if latest_cape.iloc[-1] > 30 else None},
                 {"value": f"{implied:+.1f}% ± {resid_sd:.1f}", "label": "implied real return, next 10 yrs, per year"},
                 {"value": f"{latest_cape.median():.1f}", "label": "CAPE long-run median"}]),
    ]
    sig_short = [n for n, p in (("pendulum", pg_p), ("US VIX", us_p), ("India VIX", in_p)) if p < 0.05]
    status = "supported" if r < -0.4 else ("mixed" if sig_short else "not supported")
    head = (f"Valuation is the strongest sentiment signal: CAPE vs next-10-year real returns correlates at <b>{r:.2f}</b>, and the last CAPE "
            f"({latest_cape.iloc[-1]:.0f}) implies about {implied:+.1f}% a year real. Short-term fear gauges, tested without look-ahead on non-overlapping quarters, "
            + (f"show real differences for: {', '.join(sig_short)}" if sig_short else "show no reliable edge (pendulum, US VIX and India VIX all p ≥ 0.05)")
            + f". The pendulum now reads <b>{now:.0f}</b> ({mood}).")
    for p_, r_, m_ in zip(panels, ["support", "support", "support", "support", "key", "now"], [None, "US", "US", "India", "US", None]):
        P.role(p_, r_, m_)
    claims = [
        P.claim("a6-cape", "Expensive markets (high CAPE) deliver lower 10-year returns", "Yes: the strongest market signal tested on this site, but only over a decade.",
                f"Correlation {r:.2f} since 1881 ({r_sparse:.2f} using one point per decade).", "supported" if r < -0.4 else "mixed", panels[4]["title"], None, "US",
                {"kind": "corr", "value": r}),
        P.claim("a6-vix-us", "Buy when the VIX is high (US)", "No reliable edge once tested without hindsight.", f"Next-quarter returns by VIX level: {P.fmt_p(us_p)}.",
                P.verdict_from_p(us_p), panels[2]["title"], None, "US", {"kind": "p", "value": us_p}),
        P.claim("a6-vix-in", "Buy when India VIX is high", "No reliable edge.", f"Next-quarter Nifty returns by India VIX level: {P.fmt_p(in_p)}.",
                P.verdict_from_p(in_p), panels[3]["title"], None, "India", {"kind": "p", "value": in_p}),
        P.claim("a6-pendulum", "A fear–greed gauge times the market", "No reliable edge.", f"Next-quarter S&P returns by pendulum reading: {P.fmt_p(pg_p)}.",
                P.verdict_from_p(pg_p), panels[1]["title"], None, "US", {"kind": "p", "value": pg_p}),
    ]
    now_items = [
        P.now_item("S&P fear–greed pendulum", f"{now:.0f}", f"{mood.title()} (0 fear, 100 greed). Describes the mood; doesn't predict returns.", "low", "US",
                   "bad" if now > 70 else ("good" if now < 30 else None)),
        P.now_item("CAPE-implied US real return", f"{implied:+.1f}%/yr", f"Next 10 years, ± {resid_sd:.1f}. From CAPE {latest_cape.iloc[-1]:.0f} ({latest_cape.index[-1]:%b %Y}, latest in dataset).",
                   "high", "US"),
    ]
    takeaway = "Expensive markets reliably deliver lower 10-year returns, but short-term fear and greed gauges don't time the market."
    evidence = f"CAPE vs next-10-year real return: correlation {r:.2f}. VIX and fear–greed tests: {P.fmt_p(us_p)} (US), {P.fmt_p(in_p)} (India), {P.fmt_p(pg_p)} (pendulum)."
    return {"id": "a6", "num": 6, "title": "Sentiment and crowd psychology", "question": "Do fear and greed swing like a pendulum, and does it pay to lean against them?",
            "status": status, "headline": head,
            "sources": "Yahoo Finance (^VIX, ^INDIAVIX, ^GSPC, ^NSEI); Shiller CAPE and total returns (Yale, data to 2023).",
            "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": claims, "now": now_items}
