"""Area 3 · Credit and debt cycles: Minsky, Kindleberger, Dalio, BIS financial cycle."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import BANKING_CRISES, BIS_NAMES
from cycles.stats import auroc, band_strength, spectral_test

NAMES = {"US": "United States", "JP": "Japan", "GB": "United Kingdom", "CN": "China", "IN": "India"}
COLORS = {"US": "--accent", "JP": "--accent-2", "GB": "--c3", "CN": "--c4", "IN": "--c5"}
COVID = (pd.Timestamp("2020-01-01"), pd.Timestamp("2021-12-31"))


def _panel_data(gaps):
    """Country-quarters with the gap and whether a crisis starts within 1..5 years ahead."""
    rows = []
    for c, g in gaps.items():
        crises = [pd.Timestamp(y, 7, 1) for y in BANKING_CRISES.get(c, [])]
        last = g.index[-1]
        for d, v in g.items():
            if COVID[0] <= d <= COVID[1]:
                continue  # GDP collapse distorts the ratio
            # Skip the crisis itself and its aftermath (3 years): the signal is about warning, not describing a bust.
            if any(cr <= d <= cr + pd.DateOffset(years=3) for cr in crises):
                continue
            ahead = {w: any(d < cr <= d + pd.DateOffset(years=w) for cr in crises) for w in (1, 2, 3, 5)}
            known = {w: d + pd.DateOffset(years=w) <= last for w in (1, 2, 3, 5)}
            rows.append({"c": c, "d": d, "gap": v, **{f"y{w}": ahead[w] for w in ahead}, **{f"k{w}": known[w] for w in known}})
    return pd.DataFrame(rows)


def _spreads(panels, now_items) -> str:
    """US corporate credit spreads from FRED's API, if a key is set. Context only: no claim rests on them."""
    try:
        baa = S.fred("BAA10Y")
        hy = S.fred("BAMLH0A0HYM2")
    except S.NoKey:
        return "US credit spreads not shown (set FRED_API_KEY to add them)."
    except Exception as e:
        return f"US credit spreads not shown (FRED: {type(e).__name__})."
    baa_m, hy_m = baa.resample("MS").mean(), hy.resample("MS").mean()
    panels.append(P.role(P.chart("US credit spreads", "Moody's Baa corporate yield minus the 10-year Treasury (FRED BAA10Y), and the ICE BofA US high-yield spread "
                                 "(BAMLH0A0HYM2). Spreads widen into recessions. Context only: no claim on this page rests on them.",
                                 [P.series_line(baa_m, "Baa − 10y", "--accent"), P.series_line(hy_m, "High-yield spread", "--accent-2")],
                                 {"yaxis": {"title": {"text": "points"}}}, P.recessions("1960-01-01")), "support", "US"))
    now_items.append(P.now_item("US high-yield spread", f"{hy.iloc[-1]:.2f}", f"Points over Treasuries, {hy.index[-1]:%d %b %Y} (FRED).", "low", "US"))
    return "US credit spreads (FRED API)."


def build():
    tc = S.bis("WS_TC", "2.0", "Q.US+IN+JP+CN+GB.P.A.M.770.A", "bis_tc.csv")
    gap_all = S.bis("WS_CREDIT_GAP", "1.0", "Q..P.A.C", "bis_gap_all.csv")
    ratio = {c: g.set_index("date")["value"].dropna().sort_index() for c, g in tc.groupby("BORROWERS_CTY")}
    gaps = {c: g.set_index("date")["value"].dropna().sort_index() for c, g in gap_all.groupby("BORROWERS_CTY") if c != "XM"}

    df = _panel_data(gaps)
    au = {w: auroc(df.loc[df[f"k{w}"], "gap"], df.loc[df[f"k{w}"], f"y{w}"]) for w in (1, 2, 3, 5)}
    n_crises = sum(1 for c, ys_ in BANKING_CRISES.items() for y in ys_
                   if c in gaps and gaps[c].index[0] <= pd.Timestamp(y, 1, 1) - pd.DateOffset(years=1))

    grid = []
    for t in (2, 6, 10):
        row = [f"Gap > {t}"]
        for w in (1, 3, 5):
            sub = df[df[f"k{w}"]]
            pos, neg = sub[sub[f"y{w}"]], sub[~sub[f"y{w}"]]
            tpr = (pos["gap"] > t).mean()
            fpr = (neg["gap"] > t).mean()
            row.append(f"{tpr:.0%} caught · {fpr:.0%} false")
        grid.append(row)

    # Per-crisis view: max gap in the 3 years before.
    crisis_rows = []
    for c, ys_ in sorted(BANKING_CRISES.items()):
        if c not in gaps:
            continue
        for y in ys_:
            t = pd.Timestamp(y, 7, 1)
            w = gaps[c][(gaps[c].index > t - pd.DateOffset(years=3)) & (gaps[c].index <= t)]
            if len(w) < 4:
                continue
            m = float(w.max())
            crisis_rows.append([BIS_NAMES.get(c, c), y, round(m, 1), P.pill("> +10", "good") if m > 10 else (P.pill("+2 to +10", "warn") if m > 2 else P.pill("< +2", "bad"))])

    us = ratio["US"]
    res = spectral_test(np.log(us.values), "rw", n_sur=800, min_period=6, seed=31)
    fin = band_strength(res, 15 * 4, 20 * 4)

    latest = sorted(((c, g.index[-1], float(g.iloc[-1])) for c, g in gaps.items() if g.index[-1] >= pd.Timestamp("2024-01-01")),
                    key=lambda x: -x[2])
    rank_rows = [[BIS_NAMES.get(c, c), d.strftime("%b %Y"), round(v, 1), P.pill("warning", "bad") if v > 10 else (P.pill("elevated", "warn") if v > 2 else P.pill("normal", "none"))]
                 for c, d, v in latest]

    focus = ["US", "JP", "GB", "CN", "IN"]
    panels = [
        P.chart("Private credit as % of GDP", "Total credit to households and companies (BIS). Long climbs end in busts: Japan 1990, the US and UK in 2008.",
                [P.series_line(ratio[c], NAMES[c], COLORS[c]) for c in focus if c in ratio],
                {"yaxis": {"title": {"text": "% of GDP"}}}, P.recessions("1947-01-01"), wide=True),
        P.chart("Credit gap: credit/GDP above its trend", "BIS credit-to-GDP gap for five major economies. Above +10 (dashed) is the Basel early-warning level. "
                "Shaded: 2020–21, when collapsing GDP inflated every gap (excluded from the tests).",
                [P.series_line(gaps[c], NAMES[c], COLORS[c]) for c in focus if c in gaps],
                {"yaxis": {"title": {"text": "points above trend"}}},
                [P.hline(10, "--bad", "dash"), P.hline(0, "--line", "solid"), P.vrect("2020-01-01", "2021-12-31", "--muted@0.15")]),
        P.tiles("How well does the gap warn? (44 countries)", f"AUROC: 0.5 = coin flip, 1.0 = perfect. Uses {len(df):,} country-quarters and the "
                f"{n_crises} systemic banking crises with enough data before them. 0.7+ is usually called useful.",
                [{"value": f"{au[w]:.2f}", "label": f"crisis within {w} year{'s' if w > 1 else ''}", "tone": "good" if au[w] >= 0.7 else (None if au[w] >= 0.6 else "bad")}
                 for w in (1, 2, 3, 5)]),
        P.table("Threshold and window trade-off", "Share of pre-crisis quarters flagged ('caught') vs share of calm quarters flagged ('false'), for each threshold and warning window.",
                ["Signal", "Within 1 year", "Within 3 years", "Within 5 years"], grid),
        P.table("Each crisis: highest gap in the 3 years before", "Laeven & Valencia systemic banking crises with BIS gap data.",
                ["Country", "Crisis", "Max gap", "Signal"], crisis_rows),
        P.spectrum_panel(res, "US credit/GDP: is there a financial cycle?",
                         "Spectrum of US log credit/GDP vs random walks with the same momentum. Shaded: the 15–20 year 'financial cycle' (Borio, BIS).",
                         scale=4, unit="years", bands=[(15, 20, "Financial cycle")]),
        P.table("Where credit gaps stand now", "Latest BIS readings, highest first (points above trend).", ["Country", "As of", "Gap", ""], rank_rows),
    ]
    a3 = au[3]
    status = "supported" if a3 >= 0.7 and fin > res["family"] else ("mixed" if a3 >= 0.6 or fin > 1 else "not supported")
    fin_txt = ("clears the strict bar" if fin > res["family"] else "beats the loose band only" if fin > 1 else "does not beat noise")
    head = (f"Across 44 countries and {n_crises} banking crises, the credit gap warns better than chance: AUROC <b>{a3:.2f}</b> for a crisis within 3 years "
            f"({'useful' if a3 >= 0.7 else 'modest' if a3 >= 0.6 else 'weak'}). It is a warning light, not a clock: thresholds that catch most crises also flag many calm periods. "
            f"The 15–20 year financial cycle in US credit {fin_txt} ({fin:.2f} vs strict bar {res['family']:.2f}).")
    for p_, r_ in zip(panels, ["support", "support", "key", "method", "support", "support", "now"]):
        P.role(p_, r_)
    claims = [
        P.claim("a3-gap", "Credit booms (credit gap above trend) predict banking crises",
                "Partly: a real but modest warning light, not a timer." if a3 < 0.7 else "Yes: a useful early-warning signal.",
                f"AUROC {a3:.2f} for a crisis within 3 years (0.5 = coin flip), {len(df):,} country-quarters, {n_crises} crises.",
                "supported" if a3 >= 0.7 else ("mixed" if a3 >= 0.6 else "not supported"), panels[2]["title"], None,
                metric={"kind": "auroc", "value": a3}),
        P.claim("a3-fincycle", "A 15–20 year financial cycle in credit (BIS)", "Hinted at in US credit, but not strong enough to clear the strict bar."
                if fin <= res["family"] else "Holds up in US credit.",
                f"Strength {fin:.2f} vs strict bar {res['family']:.2f}.", P.verdict_from_strength(fin, res["family"]), panels[5]["title"], (15, 20),
                metric={"kind": "strength", "value": fin, "bar": res["family"]}),
    ]
    top = latest[:3]
    now_items = [P.now_item(f"Credit gap · {BIS_NAMES.get(c, c)} (highest now)", f"{v:+.1f}", f"points above trend, {d:%b %Y}. Above +10 is the Basel warning level.", "medium",
                            "India" if c == "IN" else ("US" if c == "US" else "Global"), "bad" if v > 10 else None) for c, d, v in top]
    if "IN" in gaps:
        g_in = gaps["IN"]
        now_items.append(P.now_item("Credit gap · India", f"{g_in.iloc[-1]:+.1f}", f"points above trend, {g_in.index[-1]:%b %Y}.", "medium", "India",
                                    "bad" if g_in.iloc[-1] > 10 else None))
    spread_note = _spreads(panels, now_items)
    takeaway = "Credit booms are a real but modest warning sign for banking crises; they don't keep time."
    evidence = f"Across 44 countries and {n_crises} crises the credit gap scores AUROC {a3:.2f} (0.5 = coin flip, 0.7 = useful)."
    return {"id": "a3", "num": 3, "title": "Credit and debt cycles", "question": "Do debt booms build and bust in a repeating pattern?",
            "status": status, "headline": head,
            "sources": "BIS total credit and credit-to-GDP gap statistics (44 economies); Laeven & Valencia (2018) systemic banking crises; NBER recessions; " + spread_note,
            "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": claims, "now": now_items}
