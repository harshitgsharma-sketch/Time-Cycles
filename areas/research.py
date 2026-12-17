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


def _c(cid, claim, source, result, verdict, doc, market="India", p=None, adj=None, period=None, takeaway=None, lab=None):
    """lab: title of the chart on the New tests page (areas/lab_page.py) that settles the claim, if there is one."""
    return {"id": cid, "claim": claim, "source": source, "result": result, "verdict": verdict, "doc": doc,
            "market": market, "p": p, "adj": adj, "period": period, "takeaway": takeaway or result, "lab": lab}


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
        _c("r-move", "Spikes in US bond volatility (MOVE index) come before Nifty falls (Indraanil Guha)", "Indian YouTubers",
           "After MOVE first closed above 120 the Nifty averaged +6.5% over 60 days vs +3.0% on matched days (p 0.12). The two do move "
           "inversely on the same days (rank corr −0.27).", "not supported", "MOVE_INDEX.md", p=0.12,
           takeaway="No: they fall together on the same days, but a spike doesn't warn of further falls."),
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
                       takeaway="Yes, but it has shrunk since 2016, much of it is the turn of the month, and after Indian tax it did worse than simply holding the Sensex."))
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
        _c("r-tom-world", "Stocks rise around the turn of the month, everywhere", "World twins: 29 markets",
           "Positive in 27 of 28 markets outside India (+8.9 bp/day over other days). Since 2013 a world portfolio shows +1.7 bp (p 0.59).",
           "mixed", "WORLD_TWINS.md", market="Global", p=0.0002, lab="The turn of the month is fading everywhere",
           takeaway="It was real and worldwide, but it has almost vanished since 2013."),
        _c("r-dayafter", "The day after monthly expiry is strong in India, and only in India", "World twins and Cycle Court",
           "Sensex +24 bp over other days (p 0.0015, Holm 0.03 across 22 claims). In 20 other markets the same day averages −5 bp. "
           "Found by exploring, so it is now in the forward ledger.", "mixed", "CYCLE_COURT.md", p=0.0015, adj=0.033,
           lab="The day after expiry: India against the world",
           takeaway="The best lead in the repo: positive in both halves and in no other market tested. But it was flat in 2020–24 and found after looking, so it has to prove itself in the ledger."),
        _c("r-tuesday", "When SEBI moved expiry to Tuesday, the bounce moved with it", "Expiry natural experiment",
           "Since Sep 2025: +25.5 bp after the real Tuesday expiry vs −28.3 bp after the old Thursday date. A gap that big turns up in about "
           "5% of earlier 16-month windows.", "mixed", "EXPIRY_EXPERIMENT.md", p=0.05,
           takeaway="Yes so far, which points to expiry trading as the cause. Only 16 months of data."),
        _c("r-weekly", "Weekly option expiries move the next day too", "Expiry natural experiment",
           "Nifty and Bank Nifty weeklies, controlling for weekday: −0.9 bp, p 0.55.", "not supported", "EXPIRY_EXPERIMENT.md", p=0.55),
        _c("r-fade", "Market timing effects fade once they are known", "Life cycle of effects",
           "Ten Indian effects, 1998–2026: average strength falls 0.22 SD per decade (p 0.002), whichever effect is left out. "
           "Day-to-day momentum in the Nifty more than halved.", "supported", "EFFECT_LIFECYCLE.md", p=0.002,
           lab="Indian timing effects are shrinking", takeaway="Yes: on average they lose strength every decade, so old backtests flatter."),
        _c("r-stack", "Combining the surviving signals beats holding, after costs and tax", "Survivor stack",
           "Before tax the expiry window beats holding the Sensex on risk (Sharpe 0.82 vs 0.43). After tax: 18× vs 23× your money since 2000. "
           "Adding valuation and volatility rules didn't help (p 0.26).", "not supported", "SURVIVOR_STACK.md", p=0.26,
           lab="What tax does to the best strategy", takeaway="No: short-term tax takes the edge. Holding ended with more money."),
        _c("r-halloween", "November to April beats May to October worldwide", "World twins: 29 markets",
           "Positive in all 28 markets outside India, +1.0% a month pooled, in both halves. A world portfolio: +1.2% a month, p 0.01. "
           "India: +0.1%.", "supported", "WORLD_TWINS.md", market="Global", p=0.0097,
           takeaway="Yes around the world, on average. India is the exception: there it shows nothing."),
        _c("r-kitchin-world", "Stock markets share a 3–4 year cycle", "World twins: phase alignment",
           "Markets do move together at 30–50 months, but no more than at neighbouring lengths (p 0.20).", "not supported", "WORLD_TWINS.md",
           market="Global", p=0.2, period=(2.5, 4.2)),
        _c("r-diwali", "Stocks are strong around Diwali", "Cycle Court",
           "From 2 sessions before to 5 after: +16.5 bp/day, p 0.046, or 0.14 corrected. An earlier test with a ±5-day window found nothing.",
           "mixed", "CYCLE_COURT.md", p=0.046, adj=0.14, takeaway="A weak hint that depends on which days you count."),
        _c("r-gann7", "Years ending in 7 are bear years (Gann)", "Financial astrologers",
           "US 1872–2025: −2.0% vs +7.1% in other years (15 cases, p 0.03). Since Gann wrote it: 9 cases, p 0.08. In India 2007 and 2017 were strong.",
           "mixed", "OLGA_MORALES.md", market="US", p=0.03, adj=0.08, period=10,
           takeaway="Weak: a few bad years long ago carry it. 2027 will be the next test."),
        _c("r-voldays", "Some days reliably bring bigger moves: Budget, RBI and the day after the Fed", "Volatility calendar",
           "Sensex variance against a volatility model: Budget 3.1×, RBI policy 1.3×, day after a Fed decision 1.3× (all p < 0.05 after Holm). "
           "RBI days mattered mostly before 2014. Monthly expiry day: no extra.", "supported", "VOL_CALENDAR.md", p=0.0014, adj=0.0098, lab="Which days bring bigger moves",
           takeaway="Yes: you can't know the direction, but you can know the day."),
        _c("r-volcrush", "India VIX drops once the Budget is out", "Volatility calendar",
           "India VIX fell in 91% of 22 Budgets, by 12.7% on average (p 0.0002). The rise beforehand is unproven (p 0.06).",
           "supported", "VOL_CALENDAR.md", p=0.0002, takeaway="Yes: the fear premium leaves the market almost as soon as the speech ends."),
        _c("r-volforecast", "Adding an event calendar improves volatility forecasts", "Volatility calendar",
           "Out of sample since 2012, the event-aware model forecasts no better than plain GARCH (p 0.56).", "not supported", "VOL_CALENDAR.md", p=0.56),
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
        _c("r-mood", "When market YouTubers turn bullish, the Nifty then does worse", "Creator mood index",
           "7,270 titles from five channels: nine in ten take no side. Mood vs the next 4–12 weeks: the wrong sign, best p 0.53.",
           "not supported", "CREATOR_MOOD.md", p=0.53),
        _c("r-famous", "A famous forecaster's record shows skill", "Fake gurus",
           "Simulate 1,000 people with no skill: after 3 years the ten best show 71% hit rates, then drop to 52%. Telling a true 55% caller from "
           "luck takes about 620 calls.", "not supported", "FAKE_GURUS.md", lab="How a zero-skill guru becomes famous",
           takeaway="Not by itself: the best of many lucky guessers looks exactly like this."),
        _c("r-cricket", "Big cricket losses hit the market (national mood)", "Wild ideas",
           "After 12 big-match losses the Sensex rose the next day on average (+0.17% vs +0.04%).", "not supported", "WILD_IDEAS.md"),
    ]
    return rows


def _a7():
    return [
        _c("r-sectors", "Sector indices hide calendar, cycle or momentum patterns the Nifty misses", "Sector rerun (Bank, IT, Energy, FMCG, Auto)",
           "522 tests: 40 below p 0.05 (26 expected by luck); the 5 that survive correction are a one-episode astrology artifact "
           "and 1-day momentum. Sector-vs-Nifty moves: 3 of 59 below 0.05.", "not supported", "SECTOR_FINDINGS.md"),
        _c("r-drift", "Stocks keep drifting in the direction of their results reaction", "Results season: 186 stocks",
           "Best fifth minus worst fifth: +1.5% over the next 60 days (p 0.03), all of it after 2017. Part is survivorship: 0.13 once each stock's own "
           "average is removed.", "mixed", "STOCKS_RESULTS.md", p=0.029, lab="After results: do stocks keep drifting?",
           takeaway="A little, and only in recent years. Today's index members flatter the result."),
        _c("r-runup", "Stocks rise in the days before they report", "Results season: 186 stocks",
           "Days −5 to −2 before results: +6 bp/day (p 0.0001, both halves), about 0.25% in all. Nothing on results day itself. Found by exploring.",
           "mixed", "STOCKS_RESULTS.md", p=0.0001, takeaway="Looks real, but it was found after looking and is about the size of trading costs."),
        _c("r-resweek", "Stocks earn extra in results week", "Results season: 186 stocks",
           "Five days around results: −0.9 bp/day, p 0.70.", "not supported", "STOCKS_RESULTS.md", p=0.70),
        _c("r-early", "Early reporters tell you how the rest of an industry will do", "Results season: 186 stocks",
           "597 industry-seasons: rank correlation −0.02, p 0.61.", "not supported", "STOCKS_RESULTS.md", p=0.61),
        _c("r-stockcycles", "Individual stocks have their own cycles", "Results season: 167 stocks",
           "6 stocks below p 0.05 with 8 expected by luck; none survive a 10% false-discovery check.", "not supported", "STOCKS_RESULTS.md",
           takeaway="No: across 167 stocks there are fewer 'cycles' than luck alone would give."),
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
        _c("r-rulesearch", "Searching thousands of planet and calendar rules finds ones that keep working", "Fake gurus",
           "9,872 rules, best 1% chosen on 1997–2011: +21 points of hit rate in sample, +1.7 after (p 0.23 against the same search on shifted markets).",
           "not supported", "FAKE_GURUS.md", p=0.23, lab="The best astrology rules, before and after",
           takeaway="No: the winners looked 21 points better than chance, then fell back to about nothing."),
        _c("r-decans", "Turns and volatility follow the Sun and planets through the 36 decans (Olga Morales)", "Financial astrologers",
           "S&P 500 since 1950: turns near decan changes 31% vs 30% of all days (p 0.19); volatility link p 0.75. The Nifty shows nothing either.",
           "not supported", "OLGA_MORALES.md", market="Global", p=0.19),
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
        c = P.claim(r["id"], r["claim"], r["takeaway"], r["result"] + f" (research/{r['doc']})",
                    r["verdict"], TITLE, r["period"], r["market"], metric)
        if r["lab"]:
            c["href"] = "lab.html#" + P.slug(r["lab"])
        area["claims"].append(c)
    area.setdefault("now", []).extend(_now(aid))
    area["sources"] = (area.get("sources") or "") + " Research tests: NSE participant-wise open interest, Google Trends, IMD/NOAA, ephemeris and the creators' own videos (see research/)."
    return area


P_VERDICT = {"supported": "Holds up", "mixed": "Partly holds", "not supported": "Doesn't hold", "descriptive": "Can't be tested"}
