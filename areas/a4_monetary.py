"""Area 4 · Monetary and liquidity cycles: policy rates, yield curve, inflation, the dollar."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import NBER
from scipy.stats import binomtest

from cycles.stats import swings


def _runs(mask: pd.Series):
    """(start, end) of each run where mask is True."""
    out, start = [], None
    for d, v in mask.items():
        if v and start is None:
            start = d
        if not v and start is not None:
            out.append((start, prev)); start = None
        prev = d
    if start is not None:
        out.append((start, prev))
    return out


def _m2(panels, now_items) -> str:
    """US M2 money growth from FRED's API, if a key is set. Context only: no claim rests on it."""
    try:
        m2 = S.fred("M2SL")
    except S.NoKey:
        return "US M2 money supply not shown (set FRED_API_KEY to add it)."
    except Exception as e:
        return f"US M2 money supply not shown (FRED: {type(e).__name__})."
    g = (m2.pct_change(12) * 100).dropna()
    panels.append(P.role(P.chart("US money supply growth (M2)", "Year-on-year growth of US M2 (FRED, M2SL). Context for the liquidity story; no claim on this page rests on it.",
                                 [P.series_line(g, "M2 % y/y", "--c4", fill="tozeroy", fillcolor="--c4@0.10")],
                                 {"yaxis": {"title": {"text": "% y/y"}}}, P.recessions("1960-01-01") + [P.hline(0, "--line", "solid")]), "support", "US"))
    now_items.append(P.now_item("US M2 growth", f"{g.iloc[-1]:+.1f}%", f"Year on year, {g.index[-1]:%b %Y} (FRED).", "low", "US",
                                "bad" if g.iloc[-1] < 0 else None))
    return "US M2 money supply (FRED API)."


def build():
    pol = S.bis("WS_CBPOL", "1.0", "M.US+IN", "bis_cbpol.csv")
    rates = {c: g.set_index("date")["value"].dropna().sort_index() for c, g in pol.groupby("REF_AREA")}
    us = rates["US"]

    # Hiking and cutting cycles: swings of at least 1.5 points.
    pts = swings(us, 1.5, log=False)
    cyc_rows, hike_len, cut_len = [], [], []
    for (d0, k0, v0), (d1, k1, v1) in zip(pts, pts[1:]):
        months = round((d1 - d0).days / 30.44)
        kind = "Hiking" if k0 == "trough" else "Cutting"
        (hike_len if kind == "Hiking" else cut_len).append(months)
        rec = next((pk for pk, _ in NBER if d1 <= pd.Timestamp(pk) <= d1 + pd.DateOffset(months=30)), None) if kind == "Hiking" else None
        cyc_rows.append([kind, d0.strftime("%b %Y"), d1.strftime("%b %Y"), months, f"{v1 - v0:+.2f}",
                         (P.pill(pd.Timestamp(rec).strftime("%b %Y"), "bad") if rec else P.pill("none ≤30m", "good")) if kind == "Hiking" else "–"])
    hikes_then_rec = sum(1 for r in cyc_rows if r[0] == "Hiking" and r[5]["tone"] == "bad")
    n_hikes = sum(1 for r in cyc_rows if r[0] == "Hiking")

    # Yield curve: 10-year minus 3-month (Yahoo ^TNX, ^IRX).
    tnx, irx = S.yahoo_monthly("^TNX"), S.yahoo_monthly("^IRX")
    curve = (tnx - irx).dropna()
    inv = _runs(curve < 0)
    inv = [(a, b) for a, b in inv if (b - a).days > 60]  # ignore 1–2 month blips
    inv_rows, leads = [], []
    for a, b in inv:
        rec = next((pk for pk, _ in NBER if a <= pd.Timestamp(pk) <= a + pd.DateOffset(months=24)), None)
        lead = round((pd.Timestamp(rec) - a).days / 30.44) if rec else None
        if lead is not None:
            leads.append(lead)
        inv_rows.append([a.strftime("%b %Y"), b.strftime("%b %Y"),
                         P.pill(pd.Timestamp(rec).strftime("%b %Y"), "good") if rec else
                         (P.pill("pending", "warn") if a > curve.index[-1] - pd.DateOffset(months=24) else P.pill("no recession", "bad")),
                         lead if lead is not None else "–"])
    rec_after_1962 = [pk for pk, _ in NBER if pk >= "1965"]
    preceded = sum(any(a <= pd.Timestamp(pk) <= a + pd.DateOffset(months=24) for a, _ in inv) for pk in rec_after_1962)

    # Base rates: how often does a recession start within N months of a random month?
    peaks_ts = [pd.Timestamp(pk) for pk, _ in NBER]

    def base_rate(start, months):
        idx = pd.date_range(start, curve.index[-1] - pd.DateOffset(months=months), freq="MS")
        return float(np.mean([any(d <= p <= d + pd.DateOffset(months=months) for p in peaks_ts) for d in idx]))

    base24 = base_rate("1962-01-01", 24)
    base30 = base_rate(us.index[0], 30)
    judged = [r for r in inv_rows if r[2]["tone"] != "warn"]
    inv_hits = sum(r[2]["tone"] == "good" for r in judged)
    inv_false = len(judged) - inv_hits
    p_hike = float(binomtest(hikes_then_rec, n_hikes, base30, alternative="greater").pvalue)
    p_inv = float(binomtest(inv_hits, len(judged), base24, alternative="greater").pvalue)

    # Where are we now?
    last_inv_end = inv[-1][1] if inv else None
    months_since_inv = round((curve.index[-1] - last_inv_end).days / 30.44) if last_inv_end is not None else None
    last_turn = pts[-1]
    fed_phase = (f"easing from its {last_turn[0]:%b %Y} peak" if last_turn[1] == "peak" else f"tightening from its {last_turn[0]:%b %Y} low")
    fp = lambda p: "< 0.001" if p < 0.001 else f"{p:.3f}"

    sh = S.shiller_monthly()
    infl = sh["cpi"].pct_change(12).mul(100).dropna()
    high_all = [(a, b) for a, b in _runs(infl > 5) if (b - a).days >= 90]
    durations = [round((b - a).days / 30.44) for a, b in high_all]
    high = [(a, b) for a, b in high_all if (b - a).days > 365]
    long_share = np.mean([d >= 24 for d in durations]) if durations else float("nan")

    dxy = S.yahoo_monthly("DX-Y.NYB")
    dsw = swings(dxy, 0.25)
    dx_rows = [[k.title(), d.strftime("%b %Y"), round(v, 1)] for d, k, v in dsw]
    gaps = [(b[0] - a[0]).days / 365.25 for a, b in zip(dsw, dsw[1:]) if a[1] == "peak" and b[1] == "peak"]

    panels = [
        P.tiles("Where we are now", "Latest readings.",
                [{"value": f"{curve.iloc[-1]:+.2f}", "label": f"10y − 3m spread · {curve.index[-1]:%b %Y}", "tone": "bad" if curve.iloc[-1] < 0 else None},
                 {"value": f"{months_since_inv}m" if months_since_inv is not None else "–", "label": f"since the last inversion ended ({last_inv_end:%b %Y})" if last_inv_end is not None else "no inversion",
                  "tone": "bad" if months_since_inv is not None and months_since_inv <= 24 else None},
                 {"value": f"{us.iloc[-1]:.2f}%", "label": f"Fed policy rate · {fed_phase}"},
                 {"value": f"{rates['IN'].iloc[-1]:.2f}%", "label": f"India policy rate · {rates['IN'].index[-1]:%b %Y}"}], wide=True),
        P.tiles("Better than chance?", "Each signal's hit rate vs how often a recession starts within the same window after a random month (binomial test).",
                [{"value": f"{inv_hits}/{len(judged)}", "label": f"inversions followed by recession ≤24m (chance {base24:.0%}) · p {fp(p_inv)}",
                  "tone": "good" if p_inv < 0.05 else None},
                 {"value": f"{inv_false}", "label": "inversions with no recession (false alarms)", "tone": "bad" if inv_false else None},
                 {"value": f"{hikes_then_rec}/{n_hikes}", "label": f"hiking cycles followed by recession ≤30m (chance {base30:.0%}) · p {fp(p_hike)}",
                  "tone": "good" if p_hike < 0.05 else None}]),
        P.chart("Policy rates: US and India", "Central bank policy rates (BIS). US hiking and cutting cycles below are swings of at least 1.5 points.",
                [P.series_line(us, "US Fed funds target", "--accent"), P.series_line(rates["IN"], "India policy rate", "--accent-2")],
                {"yaxis": {"title": {"text": "%"}}}, P.recessions("1954-01-01"), wide=True),
        P.table("US hiking and cutting cycles", f"{hikes_then_rec} of {n_hikes} hiking cycles were followed by a recession within 30 months of the last hike. "
                f"Typical hiking cycle {np.median(hike_len):.0f} months, cutting cycle {np.median(cut_len):.0f} months.",
                ["Phase", "From", "To", "Months", "Change (pts)", "Recession after"], cyc_rows[::-1]),
        P.chart("Yield curve: 10-year minus 3-month", "Below zero = inverted. Grey = recessions. Inversions have preceded most US recessions since the 1960s.",
                [P.series_line(curve, "10y − 3m spread", "--accent", fill="tozeroy", fillcolor="--accent@0.12")],
                {"yaxis": {"title": {"text": "points"}}}, P.recessions("1962-01-01") + [P.hline(0, "--bad", "dash")]),
        P.table("Inversions and what followed", f"{preceded} of {len(rec_after_1962)} recessions since 1965 came within 24 months of an inversion start. "
                f"Median lead: {np.median(leads):.0f} months.", ["Inversion start", "End", "Recession", "Lead (months)"], inv_rows[::-1]),
        P.chart("US inflation since 1872", f"Year-on-year CPI (Shiller). Shaded: spells above 5% lasting over a year. Of {len(durations)} spells above 5% (3+ months), "
                f"the median lasted {np.median(durations):.0f} months and {long_share:.0%} lasted 2 years or more. High inflation clusters around wars and the 1970s, not on a fixed beat.",
                [P.series_line(infl, "CPI inflation % y/y", "--accent-2", width=1.2)], {"yaxis": {"title": {"text": "%"}}},
                [P.vrect(a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d"), "--bad@0.12") for a, b in high] + [P.hline(0, "--line", "solid")]),
        P.chart("US dollar index swings", f"Swings of at least 25% in the dollar index since 1971. Peak-to-peak gaps: {', '.join(f'{g:.0f}' for g in gaps)} years "
                "— long swings exist, but only 2–3 of them, so no test is possible.",
                [P.series_line(dxy, "Dollar index (DXY)", "--c4"),
                 P.points([d.strftime("%Y-%m-%d") for d, _, _ in dsw], [v for _, _, v in dsw], "Turning points", "--accent-2")],
                {"yaxis": {"title": {"text": "index"}}}),
    ]
    status = "supported" if p_inv < 0.05 else ("mixed" if p_hike < 0.05 or preceded / len(rec_after_1962) >= 0.7 else "not supported")
    head = (f"The yield curve inverted before <b>{preceded} of {len(rec_after_1962)}</b> recessions since 1965 (median lead {np.median(leads):.0f} months); "
            f"{inv_hits} of {len(judged)} inversions were followed by recession within 2 years vs {base24:.0%} for a random month (p {fp(p_inv)}). "
            f"Fed hiking cycles: {hikes_then_rec} of {n_hikes} vs {base30:.0%} by chance (p {fp(p_hike)}). "
            f"Now: spread {curve.iloc[-1]:+.2f}, Fed {fed_phase}. Reliable sequences, not fixed-length cycles.")
    for p_, r_ in zip(panels, ["now", "key", "support", "support", "key", "support", "support", "support"]):
        P.role(p_, r_)
    claims = [
        P.claim("a4-curve", "An inverted yield curve warns of recession", "Yes: the most reliable warning tested on this site.",
                f"{inv_hits} of {len(judged)} inversions were followed by recession within 2 years vs {base24:.0%} for a random month; median lead {np.median(leads):.0f} months.",
                P.verdict_from_p(p_inv), panels[4]["title"], None, "US", {"kind": "p", "value": p_inv}),
        P.claim("a4-hikes", "Fed hiking cycles end in recession", "Somewhat more often than chance, but far from always.",
                f"{hikes_then_rec} of {n_hikes} hiking cycles vs {base30:.0%} by chance ({P.fmt_p(p_hike)}).",
                "supported" if p_hike < 0.01 else ("mixed" if p_hike < 0.05 else "not supported"), panels[3]["title"], None, "US", {"kind": "p", "value": p_hike}),
        P.claim("a4-dollar", "The dollar moves in ~15-year swings", "Can't be tested: only two or three swings since 1971.",
                f"Peak-to-peak gaps: {', '.join(f'{g:.0f}' for g in gaps)} years.", "descriptive", panels[7]["title"], (14, 17), "US"),
        P.claim("a4-inflation", "High inflation comes in regular waves", "No fixed beat: high-inflation spells cluster around wars and the 1970s.",
                f"{len(durations)} spells above 5% since 1872; median length {np.median(durations):.0f} months.", "descriptive", panels[6]["title"], None, "US"),
    ]
    now_items = [
        P.now_item("US yield curve (10y − 3m)", f"{curve.iloc[-1]:+.2f}", ("Inverted: a recession warning." if curve.iloc[-1] < 0 else "Not inverted.") +
                   (f" Last inversion ended {last_inv_end:%b %Y}." if last_inv_end is not None else ""), "high", "US", "bad" if curve.iloc[-1] < 0 else None),
        P.now_item("Fed policy rate", f"{us.iloc[-1]:.2f}%", f"{fed_phase[0].upper() + fed_phase[1:]}.", "medium", "US"),
        P.now_item("India policy rate", f"{rates['IN'].iloc[-1]:.2f}%", f"As of {rates['IN'].index[-1]:%b %Y}.", "medium", "India"),
    ]
    m2_note = _m2(panels, now_items)
    takeaway = "The yield curve is the most reliable recession warning tested here; rates, inflation and the dollar don't follow fixed-length cycles."
    evidence = f"{inv_hits} of {len(judged)} inversions were followed by recession within 2 years, vs {base24:.0%} for a random month ({P.fmt_p(p_inv)})."
    return {"id": "a4", "num": 4, "title": "Monetary and liquidity cycles", "question": "Do interest rates, inflation and the dollar move in repeating cycles?",
            "status": status, "headline": head,
            "sources": "BIS central bank policy rates; Yahoo Finance (^TNX, ^IRX, DXY); Shiller CPI; NBER recessions; " + m2_note,
            "panels": panels, "takeaway": takeaway, "evidence": evidence, "claims": claims, "now": now_items}
