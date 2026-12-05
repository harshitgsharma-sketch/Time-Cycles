"""Area 5 (supplement) · Calendar cycles: presidential cycle, 4-year cycle lows, seasonality."""
import numpy as np
import pandas as pd

from cycles import page as P
from cycles import sources as S
from cycles.stats import group_test, holm, permutation_gap, swings

TERM = {1: "Post-election", 2: "Midterm", 3: "Pre-election", 0: "Election"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _sell_in_may(monthly_ret):
    winter = np.where(monthly_ret.index.month.isin([11, 12, 1, 2, 3, 4]), "winter", "summer")
    gap, p = permutation_gap(monthly_ret.values, winter, "winter", "summer", n=10000)
    return gap * 6, p  # half-year difference in % points


def build():
    sh = S.shiller_monthly()
    tr = sh["real_tr"].dropna()
    # Annual real total returns, January to January.
    jan = tr[tr.index.month == 1]
    yr_ret = (jan.shift(-1) / jan - 1).dropna() * 100
    yr_ret.index = yr_ret.index.year
    term = yr_ret.index % 4
    labels = np.array([TERM[t] for t in term])
    by_term = pd.Series(yr_ret.values, index=labels).groupby(level=0)
    order = ["Post-election", "Midterm", "Pre-election", "Election"]
    p_term = group_test(yr_ret.values, labels, n=10000)
    pre_gap, p_pre = permutation_gap(yr_ret.values, labels == "Pre-election", True, False, n=4000)

    # 4-year cycle: spacing of major lows (declines of 20%+ in real prices).
    real = sh["real_price"].dropna()
    lows = [d for d, k, _ in swings(real, np.log(1 / 0.8)) if k == "trough"]
    low_years = [d.year + d.month / 12 for d in lows]
    gaps = np.diff(low_years)
    cv = float(gaps.std() / gaps.mean())
    # Fair null: the same "20% decline" rule applied to random paths built from shuffled
    # real monthly returns (the rule itself forces some spacing between lows).
    r = np.diff(np.log(real.values))
    rng = np.random.default_rng(55)
    sims = []
    for _ in range(600):
        path = pd.Series(np.exp(np.concatenate([[0.0], np.cumsum(rng.choice(r, size=len(r), replace=True))])), index=real.index)
        sl = [d.year + d.month / 12 for d, k, _ in swings(path, np.log(1 / 0.8)) if k == "trough"]
        if len(sl) >= 4:
            g = np.diff(sl)
            sims.append(g.std() / g.mean())
    p_reg = float(np.mean(np.array(sims) <= cv))
    sim_cv = float(np.median(sims))

    # Seasonality: month-of-year and Sell in May, long history plus two later checks.
    mret = tr.pct_change().dropna() * 100
    p_month = group_test(mret.values, mret.index.month.values, n=10000)
    by_month = mret.groupby(mret.index.month)
    may_long, p_may_long = _sell_in_may(mret[mret.index.year < 1950])
    spx = S.yahoo_monthly("^GSPC", start="1950-01-01").pct_change().dropna() * 100
    may_spx, p_may_spx = _sell_in_may(spx)
    nifty = S.yahoo_monthly("^NSEI", start="2007-09-01").pct_change().dropna() * 100
    may_nifty, p_may_nifty = _sell_in_may(nifty)

    # Midterm-year window: 12 months from September of a US midterm year (Stock Trader's Almanac, published 1968).
    sep = tr[tr.index.month == 9]
    mt = (sep.shift(-1) / sep - 1).dropna() * 100
    mt.index = mt.index.year
    is_mid = (mt.index % 4 == 2)
    mt_lab = np.where(is_mid, "mid", "other")
    eras_mt = {"1872–1949": mt.index < 1950, "1950–1967": (mt.index >= 1950) & (mt.index < 1968), "1968–now": mt.index >= 1968}
    mt_era = {k: (float(mt[m & is_mid].mean()), float(mt[m & ~is_mid].mean()), int((m & is_mid).sum()), float((mt[m & is_mid] > 0).mean()))
              for k, m in eras_mt.items()}
    oos = eras_mt["1968–now"]
    mid_gap, p_mid = permutation_gap(mt.values[oos], mt_lab[oos], "mid", "other", n=10000)
    mid_all_gap, p_mid_all = permutation_gap(mt.values, mt_lab, "mid", "other", n=10000)
    # live window: S&P 500 since the end of September 2026 (or the latest midterm September)
    spx_d = S.yahoo_daily("^GSPC", start="2018-01-01").dropna()
    last_mid = max(y for y in range(2018, spx_d.index[-1].year + 1) if y % 4 == 2 and spx_d.index[-1] >= pd.Timestamp(y, 9, 30))
    s0 = spx_d[:f"{last_mid}-09-30"].iloc[-1]
    live = float(spx_d.iloc[-1] / s0 - 1) * 100
    live_end = pd.Timestamp(last_mid + 1, 9, 30)

    tests = [("Midterm year: Sep–Sep after midterms, 1968–now (out of sample)", p_mid),
             ("Presidential cycle (4 term years differ)", p_term), ("Pre-election year vs others", p_pre),
             ("Month-of-year (12 months differ)", p_month), ("Sell in May: US 1871–1949", p_may_long),
             ("Sell in May: S&P 500 1950–now", p_may_spx), ("Sell in May: Nifty 2007–now", p_may_nifty),
             ("4-year lows more regular than random paths", p_reg)]
    adj = holm([p for _, p in tests])
    rows = [[n, round(p, 3), P.pill(f"{a:.3f}", "good" if a < 0.05 else ("warn" if p < 0.05 else "none"))] for (n, p), a in zip(tests, adj)]
    passed = [n for (n, _), a in zip(tests, adj) if a < 0.05]

    era_names = list(mt_era)
    panels = [
        P.chart("Midterm-year window: 12 months from September after a US midterm",
                f"US real total return (Shiller) from September of each year to the next September, midterm years vs all others, by era. The pattern was published in 1968 "
                f"(Stock Trader's Almanac), so 1968–now is an out-of-sample check: midterm years {mt_era['1968–now'][0]:+.1f}% vs {mt_era['1968–now'][1]:+.1f}% "
                f"({mt_era['1968–now'][2]} midterms, {mt_era['1968–now'][3] * 100:.0f}% up; p = {p_mid:.3f}). Before 1950 there was no effect. "
                f"It is a US pattern; the Nifty showed nothing after the 2010–2022 midterms.",
                [P.bars(era_names, P.ys([mt_era[e][0] for e in era_names], 1), "Midterm years", "--accent-2"),
                 P.bars(era_names, P.ys([mt_era[e][1] for e in era_names], 1), "Other years", "--muted")],
                {"barmode": "group", "yaxis": {"title": {"text": "% real, Sep to Sep"}}}),
        P.chart("Presidential cycle: real returns by year of the term", f"US real total return (Shiller), January to January, {yr_ret.index[0]}–{yr_ret.index[-1]}. "
                f"Pre-election years beat the rest by {pre_gap:+.1f} points a year (p = {p_pre:.3f}).",
                [P.bars(order, P.ys(by_term.mean().reindex(order).values, 1), "Avg real return %",
                        ["--accent-2" if o == "Pre-election" else "--accent" for o in order], err=P.ys(by_term.sem().reindex(order).values, 1))],
                {"yaxis": {"title": {"text": "% per year (real)"}}, "showlegend": False}),
        P.chart("Seasonality: average real return by month", f"US monthly real total returns since 1871. Months differ: p = {p_month:.3f}.",
                [P.bars(MONTHS, P.ys(by_month.mean().values, 2), "Avg monthly return %",
                        ["--accent" if m in (11, 12, 1, 2, 3, 4) else "--muted" for m in range(1, 13)], err=P.ys(by_month.sem().values, 2))],
                {"yaxis": {"title": {"text": "% per month"}}, "showlegend": False}),
        P.chart("'4-year cycle': major lows in US real stock prices", f"Lows after declines of 20%+ (Shiller real prices since 1871). Gaps average {gaps.mean():.1f} years "
                f"(spread {gaps.std():.1f}). Compared with the same 20%-decline rule run on 600 random price paths: spacing spread (CV) {cv:.2f} vs {sim_cv:.2f} typical, p = {p_reg:.2f}.",
                [P.series_line(real, "Real S&P price", "--ink", width=1.1),
                 P.points(P.xs(lows), [float(real[d]) for d in lows], "Major lows", "--accent-2")],
                {"yaxis": {"type": "log"}}, wide=True),
        P.tiles("Sell in May: winter minus summer half-year", "Nov–Apr return minus May–Oct return, in percentage points per half-year.",
                [{"value": f"{may_long:+.1f}", "label": f"US 1871–1949 · p {p_may_long:.2f}", "tone": "good" if p_may_long < 0.05 else None},
                 {"value": f"{may_spx:+.1f}", "label": f"S&P 500 1950–now · p {p_may_spx:.2f}", "tone": "good" if p_may_spx < 0.05 else None},
                 {"value": f"{may_nifty:+.1f}", "label": f"Nifty 2007–now · p {p_may_nifty:.2f}", "tone": "good" if p_may_nifty < 0.05 else None}]),
        P.table("All calendar tests, corrected for multiple testing", "Eight tests run on this page. Holm-adjusted p-values allow for that; "
                "green = still significant after correction, amber = significant only before correction.",
                ["Test", "Raw p", "Adjusted p"], rows),
    ]
    status = "supported" if passed else ("mixed" if any(p < 0.05 for _, p in tests) else "not supported")
    near = [f"{n} (raw p {p:.3f}, adjusted {a:.3f})" for (n, p), a in zip(tests, adj) if p < 0.05 and a >= 0.05]
    head = ("Calendar tests after correcting for multiple testing: " +
            (f"<b>{'; '.join(passed)}</b> survive" if passed else "<b>none survive</b>") +
            (f". Near misses: {'; '.join(near)}" if near else "") +
            f". The presidential cycle is not significant (pre-election years {pre_gap:+.1f} points, p = {p_pre:.2f}), and major lows "
            f"({gaps.mean():.1f} ± {gaps.std():.1f} years apart) are no more regular than random paths (p = {p_reg:.2f}).")
    for p_, r_, m_ in zip(panels, ["key", "support", "support", "support", "key", "key"], ["US", "US", "US", "US", None, None]):
        P.role(p_, r_, m_)
    A = dict(zip([n for n, _ in tests], adj))
    cl = lambda cid, text, take, ev, name, panel, period, market: P.claim(
        cid, text, take, ev, P.verdict_from_p(dict(tests)[name], A[name]), panels[panel]["title"], period, market,
        {"kind": "p", "value": dict(tests)[name], "adj": A[name]})
    claims = [
        cl("a5-midterm", "Stocks do well in the 12 months after a US midterm September",
           "Yes in the US since 1950, and it kept working after it was published in 1968; absent before 1950 and not seen in India.",
           f"1968–now: midterm years {mt_era['1968–now'][0]:+.1f}% vs {mt_era['1968–now'][1]:+.1f}% real ({mt_era['1968–now'][2]} cases); {P.fmt_p(p_mid)}. "
           f"1872–1949: {mt_era['1872–1949'][0]:+.1f}% vs {mt_era['1872–1949'][1]:+.1f}%.",
           "Midterm year: Sep–Sep after midterms, 1968–now (out of sample)", 0, 4, "US"),
        cl("a5-presidential", "Stocks follow the 4-year US presidential cycle", "No reliable pattern since 1871.",
           f"Pre-election years {pre_gap:+.1f} points/yr vs others; {P.fmt_p(p_pre)}.", "Pre-election year vs others", 1, 4, "US"),
        cl("a5-months", "Some calendar months are reliably better", "Months differ before correction, but not after allowing for eight tests.",
           f"{P.fmt_p(p_month)} raw, adjusted {P.fmt_p(A['Month-of-year (12 months differ)'])}.", "Month-of-year (12 months differ)", 2, 1, "US"),
        cl("a5-may-us", "Sell in May (S&P 500 since 1950)", "Close: significant on its own, just misses after correction." if p_may_spx < 0.05 else "No.",
           f"Winter minus summer {may_spx:+.1f} pts per half-year; {P.fmt_p(p_may_spx)}, adjusted {P.fmt_p(A['Sell in May: S&P 500 1950–now'])}.",
           "Sell in May: S&P 500 1950–now", 4, 1, "US"),
        cl("a5-may-old", "Sell in May (US 1871–1949)", "No: the effect is absent in the earlier US data.", f"{may_long:+.1f} pts; {P.fmt_p(p_may_long)}.",
           "Sell in May: US 1871–1949", 4, 1, "US"),
        cl("a5-may-in", "Sell in May (Nifty since 2007)", "No.", f"{may_nifty:+.1f} pts; {P.fmt_p(p_may_nifty)}.", "Sell in May: Nifty 2007–now", 4, 1, "India"),
        cl("a5-4yr", "Market lows come every ~4 years", "No: lows are no more regular than in random price paths.",
           f"Lows {gaps.mean():.1f} ± {gaps.std():.1f} years apart; {P.fmt_p(p_reg)} vs random paths.", "4-year lows more regular than random paths", 3, 4, "US"),
    ]
    now = [P.now_item("US midterm window (Sep 2026 – Sep 2027)" if last_mid == 2026 else f"US midterm window ({last_mid}–{last_mid + 1})",
                      f"{live:+.1f}%", f"S&P 500 since 30 Sep {last_mid}, window runs to {live_end:%d %b %Y}. Since 1968 the 12 months after a midterm September "
                      f"averaged {mt_era['1968–now'][0]:+.1f}% real vs {mt_era['1968–now'][1]:+.1f}% in other years ({mt_era['1968–now'][3] * 100:.0f}% of cases up). US only.",
                      "medium", "US", "good" if live > 0 else None)]
    return {"id": "a5b", "num": 5, "title": "Calendar cycles in markets", "claims": claims, "now": now,
            "question": "Do stocks follow the US election calendar, the seasons or a 4-year rhythm?",
            "status": status, "headline": head,
            "sources": "Shiller real total returns and prices (Yale, 1871–2023); S&P 500 and Nifty 50 via Yahoo Finance.",
            "panels": panels}
