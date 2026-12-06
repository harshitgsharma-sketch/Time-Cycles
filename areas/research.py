"""Findings from research/ (YouTube creators, flows, astrology, wild ideas, positioning) added to the area pages.

The studies in research/*.md were run once (dates in each write-up) and are summarised here as claims, so they show
up on Findings, All claims, the Cycle map and the area pages. Two are read live from research/out/*.json because
they carry a current reading: the F&O expiry window (next windows) and derivatives positioning (today's percentiles).

run.py calls extend(area) after each area's build().
"""
from __future__ import annotations

import json
from pathlib import Path

from cycles import page as P

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "out"
TITLE = "Research tests: YouTube creators and new directions"
HELP = ("Claims taken from market YouTubers (Indian and global), financial astrologers and new 'mechanism' ideas, each tested "
        "on the Nifty, Sensex or S&P against a fair null (random dates, shuffled calls or random price paths), with multiple-testing "
        "correction. Full write-ups are in the repo's research/ folder (file named in the last column).")
TONE = {"supported": "good", "mixed": None, "not supported": "bad", "descriptive": None}


def _json(name):
    f = OUT / name
    return json.loads(f.read_text()) if f.exists() else None


def _c(cid, claim, source, result, verdict, doc, market="India", p=None, adj=None, period=None, takeaway=None):
    return {"id": cid, "claim": claim, "source": source, "result": result, "verdict": verdict, "doc": doc,
            "market": market, "p": p, "adj": adj, "period": period, "takeaway": takeaway or result}


# ------------------------------------------------------------ claims per area

def _a4():
    return [
        _c("r-dollar", "A strong dollar hurts Indian stocks", "Wild ideas: credit and liquidity",
           "Dollar index up over the past year → weaker Sensex over the next (rank corr −0.26, the same in both halves); "
           "doesn't survive correction for 7 tests. USD/INR goes the other way.", "mixed", "WILD_IDEAS.md", p=0.046,
           takeaway="A weak hint: a strong dollar over a year came before a weaker Sensex, but it doesn't survive the correction for 7 tests."),
        _c("r-credit-in", "India's credit gap, Fed phases and US yields time Indian stocks", "Wild ideas: credit and liquidity",
           "No signal for the Sensex's next 12 months, using only data known at the time.", "not supported", "WILD_IDEAS.md"),
        _c("r-leadlag", "World markets lead the Nifty by weeks or months", "Wild ideas: global lead-lag",
           "Daily yes: today's S&P move correlates 0.23 with the Nifty's next day (overnight news). Past 1–6 months of the S&P, "
           "Hang Seng, crude or dollar → Nifty next month: nothing (all p > 0.14).", "not supported", "WILD_IDEAS.md",
           takeaway="Only overnight news carries over (S&P today → Nifty tomorrow); nothing at monthly horizons."),
        _c("r-oil10", "Crude oil leads stocks by 10 years (McClellan)", "Global cycle creators",
           "Correlation 0.12 with the S&P 10 years later (p 0.14 vs phase-randomised oil); only fits since 1999.",
           "not supported", "CREATOR_CYCLES.md", market="US", p=0.14, period=10),
    ]


def _a5():
    rows = []
    fl = (_json("flows_calendar.json") or {}).get("sensex", {}).get("events", {})
    after = fl.get("5 days after expiry", {})
    cal = (_json("cycle_strength.json") or {}).get("calibration", {})
    fake = cal.get("top_agreement_markets_x_methods", [])
    cal_n, cal_runs = sum(a >= cal.get("real_top_agreement", 0) for a in fake), len(fake)
    cal_p = (cal_n + 1) / (cal_runs + 1) if fake else None  # share of fake markets agreeing at least as much
    tax, qend = fl.get("Advance-tax drain (5 days to the 15th)", {}), fl.get("Quarter-end (last 5 days)", {})
    ew = _json("expiry_window.json")
    if ew:
        n, s = ew["nifty"]["eras"]["All"], ew["sensex"]["eras"]["All"]
        rows.append(_c("r-expiry", "Most index gains come from the day after monthly F&O expiry to the 3rd trading day of the next month",
                       "Forced-flow calendar",
                       f"{100 * n['share_of_days']:.0f}% of days earned {100 * n['share_of_gains']:.0f}% of Nifty gains since 2007 "
                       f"({n['in_pct_yr']:+.0f}%/yr inside vs {n['out_pct_yr']:+.1f}%/yr outside) and {100 * s['share_of_gains']:.0f}% of Sensex gains since 2000. "
                       f"Window beat the rest in {ew['nifty']['years_window_beat_rest']} years; the 5 days after expiry pass Holm on the Sensex "
                       f"({after.get('excess_bp_per_day', 0):+.0f} bp/day). Weaker since 2016.",
                       "supported", "FLOW_CYCLES.md", p=after.get("p"), adj=after.get("p_holm"),
                       takeaway="Yes: the strongest timing effect in the repo, though smaller since 2016."))
    rows += [
        _c("r-qend", "Quarter-end dressing lifts stocks; advance-tax weeks drag", "Forced-flow calendar",
           f"Sensex quarter-end {qend.get('excess_bp_per_day', 0):+.1f} bp/day (p {qend.get('p', 1):.3f}, Holm {qend.get('p_holm', 1):.2f}), "
           f"advance-tax week {tax.get('excess_bp_per_day', 0):+.1f} bp/day (p {tax.get('p', 1):.3f}, Holm {tax.get('p_holm', 1):.2f}); both fade after 2012.",
           "mixed", "FLOW_CYCLES.md", p=tax.get("p"), adj=tax.get("p_holm")),
        _c("r-rsi", "RSI regime rules time the Nifty (Malkansview)", "Indian YouTubers",
           "GFS bull, bull range and bear range: no edge (bear range goes the wrong way, +4.1% over 3 months). "
           "Value Buy: +7.2% over 3 months but only 6 episodes.", "not supported", "CREATOR_IDEAS.md", p=0.49),
        _c("r-squeeze", "A volatility squeeze comes before a big move (Ashish Kyal)", "Indian YouTubers",
           "Opposite: the next 20 days were calmer (volatility 0.72× normal vs 0.85× for random paths).",
           "not supported", "CREATOR_IDEAS.md"),
        _c("r-analog", "Recent price shape repeats a past year ('footprints', analogs)", "Indian YouTubers",
           "Forecast vs outcome rank correlation 0.02 (1 month) and −0.08 (3 months); direction right 52% vs 58–64% for always-long.",
           "not supported", "CREATOR_IDEAS.md", p=0.29),
        _c("r-banks", "Bank Nifty leading means the Nifty follows", "Indian YouTubers",
           "Rank correlation with the Nifty's next month −0.02 (p 0.51–0.55).", "not supported", "CREATOR_IDEAS.md", p=0.51),
        _c("r-sharad", "A Gann/'footprints' YouTuber's dated Nifty calls have skill (Sharad Jhunjhunwala)", "Scored calls",
           "27 calls: 41–44% right at 1–3 months vs 56–74% for always-long; following them lost 2.0% per call over 3 months vs +4.7% long. "
           "Targets reached: 0 of 3.", "not supported", "CREATOR_CALLS.md", p=0.77),
        _c("r-hickson", "Hurst-cycle forecasts have skill (David Hickson, S&P 500)", "Scored calls",
           "143 calls: 54% right at 1 month vs 61% for always-long (shuffled-labels p 0.09); 50% vs 73% at 3 months. "
           "Bull calls fine, bear calls mark weaker months, not falls.", "not supported", "HICKSON_CALLS.md", market="US", p=0.09),
        _c("r-ecm", "Armstrong's Economic Confidence Model dates mark turns (8.6 / 2.15 years)", "Global cycle creators",
           "Swing turn within a month of 45% of 20 dates vs 35% for any date (p 0.31); next 3 months exactly average.",
           "not supported", "CREATOR_CYCLES.md", market="US", p=0.31, period=8.6),
        _c("r-34y", "Relaxing the strict bar reveals a real market cycle", "Relaxed 5-method cycle scan",
           f"Strongest: ~3.4 years, 2–3× noise in three stock series (p 0.01–0.09 each), but {cal_n} of {cal_runs} shuffled fake markets show at least as much "
           "agreement across methods and markets, and it fails both halves and out of sample.", "not supported", "CYCLE_STRENGTH.md",
           market="Global", p=cal_p, period=3.4,
           takeaway="No: the best relaxed candidate (~3.4 years) is what noise produces; treat it as context, not timing."),
        _c("r-frozen", "Cycles found by machine in the past keep working", "Wild ideas: machine-found cycles",
           "Cycles fitted on the first half and frozen called direction worse than always-long in the second (44–48% vs 67–70%).",
           "not supported", "WILD_IDEAS.md"),
    ]
    return rows


def _a6():
    rows = []
    fp = _json("fii_positioning.json")
    if fp:
        t = {(r["signal"], r["tail"], r["h"]): r for r in fp["tests"]}
        fii = t.get(("FII long share", "bottom 10%", 20))
        cli = t.get(("Client long share", "bottom 10%", 20))
        if fii:
            rows.append(_c("r-fii-short", "Record FII shorts in index futures mark Nifty bottoms (Indiacharts)", "Derivatives positioning",
                           f"{fii['n']} episodes since 2013: next 20 days {fii['mean_pct']:+.1f}% vs {fii['matched_mean_pct']:+.1f}% on days after a similar fall "
                           f"(p {fii['p_matched']:.2f}). Fails at every threshold and window tried.", "not supported", "POSITIONING.md",
                           p=fii["p_matched"], adj=fii["p_matched_holm"]))
        if cli:
            rows.append(_c("r-retail-short", "Retail traders heavily short in index futures → the Nifty rallies", "Derivatives positioning",
                           f"{cli['n']} episodes: next 20 days {cli['mean_pct']:+.1f}% vs {cli['matched_mean_pct']:+.1f}% matched "
                           f"(p {cli['p_matched']:.3f}; {cli['p_matched_holm']:.2f} after correcting for 18 tests). Positive in both halves "
                           f"({cli['half1']['mean_pct']:+.1f}% / {cli['half2']['mean_pct']:+.1f}%).", "mixed", "POSITIONING.md",
                           p=cli["p_matched"], adj=cli["p_matched_holm"],
                           takeaway="A hint: when retail is unusually short, the Nifty did better over the next month, but it doesn't survive correction."))
        rows.append(_c("r-callput", "Extreme retail call or put buying marks reversals", "Derivatives positioning",
                       "Clients' index call share of option longs at a past-only extreme: no difference at 5–60 days (p 0.47–0.81).",
                       "not supported", "POSITIONING.md",
                       p=min(r["p_matched"] for r in fp["tests"] if r["signal"] == "Client call share")))
    rows += [
        _c("r-trends", "Surges in retail interest (Google searches) mark tops", "Flow research: retail waves",
           "Searches spike at tops and bottoms; after accounting for the past year's move they add little (p 0.07–0.31).",
           "not supported", "FLOW_CYCLES.md", p=0.07),
        _c("r-cricket", "Big cricket losses hit the market (national mood)", "Wild ideas",
           "After 12 big-match losses the Sensex rose the next day on average (+0.17% vs +0.04%).", "not supported", "WILD_IDEAS.md"),
    ]
    return rows


def _a7():
    return [
        _c("r-sectors", "Sector indices hide calendar, cycle or momentum patterns the Nifty misses", "Sector rerun (Bank, IT, Energy, FMCG, Auto)",
           "522 tests: 40 below p 0.05 (26 expected by luck); the 5 that survive correction are a one-episode astrology artifact "
           "and 1-day momentum. Sector-vs-Nifty moves: 3 of 59 below 0.05.", "not supported", "SECTOR_FINDINGS.md"),
        _c("r-navratri", "Autos rally from Navratri to Dhanteras", "Wild ideas: Hindu calendar",
           "Nifty Auto +2.7% on average, up in 75% of years (p 0.09). Pitru Paksha shows no weakness in the index or gold.",
           "mixed", "WILD_IDEAS.md", p=0.09),
    ]


def _a10():
    return [
        _c("r-nakshatra", "The Moon's nakshatra decides the day's direction", "Financial astrologers",
           "Nifty F 0.75 (p 0.81), Sensex p 0.98; the 'best 9 nakshatras' picked in-sample did worse out of sample.",
           "not supported", "ASTRO_CREATORS.md", p=0.81),
        _c("r-venus", "Big moves when Venus's latitude is near 0° or 3° (Bayer's rule)", "Financial astrologers",
           "Moves 1.01× normal on the Nifty (p 0.39), 0.98× on the Sensex.", "not supported", "ASTRO_CREATORS.md", p=0.39),
        _c("r-slowplanets", "Slow-planet combinations time crashes and long trends", "Financial astrologers (long horizon)",
           "13 rules on 155 years of US stocks, the Sensex and Nifty: none holds (best p 0.14). Bearish combinations are active in 86% of all months.",
           "not supported", "ASTRO_LONG.md", market="Global", p=0.14),
        _c("r-astrocalls", "Astrologers' dated Nifty calls come true", "Financial astrologers",
           "Short-horizon: 0 of 3 right, 1 open and going the wrong way. Long-horizon: 2 right, 4 wrong, 3 open.",
           "not supported", "ASTRO_CREATORS.md"),
        _c("r-geomag", "Geomagnetic storms lower returns", "Wild ideas: space weather",
           "Days after storms show no lower returns on the S&P (1950–), Sensex or Nifty.", "not supported", "WILD_IDEAS.md", market="Global"),
        _c("r-monsoon", "A bad monsoon hurts Indian stocks", "Flow research: monsoon chain",
           "Each economic link is real (El Niño → drought p 0.0004; farm output −2.7% vs +4.8%), but the Sensex rose more after droughts "
           "(+23% vs +10%, 5 cases).", "not supported", "FLOW_CYCLES.md",
           takeaway="El Niño causes droughts that cut farm output, but stocks didn't fall after droughts."),
    ]


CLAIMS = {"a4": _a4, "a5": _a5, "a6": _a6, "a7": _a7, "a10": _a10}


# ------------------------------------------------------------ now readings

def _now(aid):
    out = []
    if aid == "a5":
        ew = _json("expiry_window.json")
        if ew and ew.get("upcoming"):
            u = ew["upcoming"][0]
            out.append(P.now_item("Next expiry-to-month-start window", u["window"],
                                  f"After the {u['expiry']} monthly expiry, {u['trading_days']} trading days. Historically most index gains fell in these windows; smaller since 2016.",
                                  "medium", "India"))
    if aid == "a6":
        fp = _json("fii_positioning.json")
        if fp:
            f, c = fp["now"]["FII long share"], fp["now"]["Client long share"]
            out.append(P.now_item("FII index-futures long share", f"{100 * f['value']:.0f}%",
                                  f"{100 * f['past_pct']:.0f}th percentile of the past two years ({f['date']}). Record FII shorts have not marked bottoms.",
                                  "low", "India"))
            extreme = c["past_pct"] <= 0.10
            out.append(P.now_item("Retail index-futures long share", f"{100 * c['value']:.0f}%",
                                  f"{100 * c['past_pct']:.0f}th percentile ({c['date']}). "
                                  + ("In the bottom 10%: a weak bullish hint." if extreme else "Not at an extreme (the weak bullish hint needs the bottom 10%)."),
                                  "low", "India", "good" if extreme else None))
    return out


# ------------------------------------------------------------ hook

def extend(area: dict) -> dict:
    aid = area["id"]
    if aid not in CLAIMS:
        return area
    rows = CLAIMS[aid]()
    if not rows:
        return area
    panel = P.table(TITLE, HELP, ["Claim (source · write-up)", "Result", "Verdict"],
                    [[f"{r['claim']} ({r['source']} · research/{r['doc']})", r["result"],
                      {"pill": P_VERDICT[r["verdict"]], "tone": TONE[r["verdict"]]}] for r in rows], wide=True)
    P.support(panel)
    area["panels"].append(panel)
    for r in rows:
        metric = {"kind": "p", "value": r["p"], "adj": r["adj"]} if r["p"] is not None else None
        area["claims"].append(P.claim(r["id"], r["claim"], r["takeaway"], r["result"] + f" (research/{r['doc']})",
                                      r["verdict"], TITLE, r["period"], r["market"], metric))
    area.setdefault("now", []).extend(_now(aid))
    area["sources"] = (area.get("sources") or "") + " Research tests: NSE participant-wise open interest, Google Trends, IMD/NOAA, ephemeris and the creators' own videos (see research/)."
    return area


P_VERDICT = {"supported": "Holds up", "mixed": "Partly holds", "not supported": "Doesn't hold", "descriptive": "Can't be tested"}
