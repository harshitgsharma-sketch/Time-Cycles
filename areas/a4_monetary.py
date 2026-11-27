"""Area 4 · Monetary and liquidity cycles: policy rates, yield curve, inflation, the dollar."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.reference import NBER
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

    sh = S.shiller_monthly()
    infl = sh["cpi"].pct_change(12).mul(100).dropna()
    high = _runs(infl > 5)
    high = [(a, b) for a, b in high if (b - a).days > 365]

    dxy = S.yahoo_monthly("DX-Y.NYB")
    dsw = swings(dxy, 0.25)
    dx_rows = [[k.title(), d.strftime("%b %Y"), round(v, 1)] for d, k, v in dsw]
    gaps = [(b[0] - a[0]).days / 365.25 for a, b in zip(dsw, dsw[1:]) if a[1] == "peak" and b[1] == "peak"]

    panels = [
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
        P.chart("US inflation since 1872", "Year-on-year CPI (Shiller). Shaded: spells above 5% lasting over a year. High-inflation eras cluster around wars and the 1970s, not on a fixed beat.",
                [P.series_line(infl, "CPI inflation % y/y", "--accent-2", width=1.2)], {"yaxis": {"title": {"text": "%"}}},
                [P.vrect(a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d"), "--bad@0.12") for a, b in high] + [P.hline(0, "--line", "solid")]),
        P.chart("US dollar index swings", f"Swings of at least 25% in the dollar index since 1971. Peak-to-peak gaps: {', '.join(f'{g:.0f}' for g in gaps)} years "
                "— long swings exist, but only 2–3 of them, so no test is possible.",
                [P.series_line(dxy, "Dollar index (DXY)", "--c4"),
                 P.points([d.strftime("%Y-%m-%d") for d, _, _ in dsw], [v for _, _, v in dsw], "Turning points", "--accent-2")],
                {"yaxis": {"title": {"text": "index"}}}),
    ]
    status = "supported" if preceded / len(rec_after_1962) >= 0.7 else "mixed"
    head = (f"The yield curve inverted before <b>{preceded} of {len(rec_after_1962)}</b> recessions since 1965 (median lead {np.median(leads):.0f} months), and "
            f"<b>{hikes_then_rec} of {n_hikes}</b> Fed hiking cycles ended in recession within 30 months. These are reliable sequences, not fixed-length cycles: "
            "the timing between them varies a lot.")
    return {"id": "a4", "num": 4, "title": "Monetary and liquidity cycles", "question": "Do interest rates, inflation and the dollar move in repeating cycles?",
            "status": status, "headline": head,
            "sources": "BIS central bank policy rates; Yahoo Finance (^TNX, ^IRX, DXY); Shiller CPI (Yale); NBER recessions. US M2 money supply not included (FRED blocks scripted downloads).",
            "panels": panels}
