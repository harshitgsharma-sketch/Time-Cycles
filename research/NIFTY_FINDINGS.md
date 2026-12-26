# Nifty 50 and time cycles: what 36 years of daily data say

*Run 29 Nov 2026. Data: NSE (niftyindices.com) daily closes 3 Jul 1990 – 27 Nov 2026 (8,852 days); month-end P/E, P/B, dividend yield from Jan 1999 and total return index from Jun 1999. Planet positions computed offline (PyEphem). Code: [`nifty_deep.py`](nifty_deep.py), [`ephemeris.py`](ephemeris.py); raw numbers: [`out/results.json`](out/results.json).*

## The short version

| Idea | Verdict on the Nifty | Key number |
|---|---|---|
| Hurst cycles (20 wk, 40 wk, 18 mo, 54 mo) | **No**, even with twice the data and a fairer bar | best strength 1.46 vs bar 2.50 |
| Market lows on a regular clock | **No**: lows are *less* regular than random; they bunch together | spacing CV 0.84 vs 0.66 random |
| W.D. Gann time counts, anniversaries, seasonal dates, Fibonacci time, Square of Nine | **No** | all 5 adjusted p = 1.00 |
| Benner cycle years | **No** | beat the average in 1 of 4 windows |
| Moon phase, eclipses, Mercury/Venus/Mars/Jupiter/Saturn retrograde, Jupiter/Saturn/Rahu signs, Jupiter–Saturn angle | **No** (returns and volatility) | 24 tests, none survive; 2 near misses disappear on checking |
| Turning points near planetary stations, eclipses, aspects, new/full moons | **No** | 7 tests, none |
| Month of year, Sell in May, Diwali window | **No** | adjusted p = 1.00 |
| Day of week (Wednesday strong) | **Only in 1990–2007**, gone since | an old settlement-era effect |
| **Turn of month** (last day + first 3 trading days) | **Yes**, in both halves | +0.145% a day more than other days; adjusted p 0.003 |
| **Valuation** (P/B, dividend yield) → next 3–5 years | **Yes, but weakening** | P/B vs 5-year return r = −0.65; since 2012 only −0.26 |

**Bottom line:** none of the time-based cycles, Gann rules or planetary cycles predict the Nifty. What does carry information is not a clock: **valuation** (cheap markets have paid more over the next few years, though less reliably since 2012) and one small calendar effect (**turn of the month**). The Nifty's real rhythm is **clustered volatility**: storms bunch together, then calm returns.

---

## 1. Questioning the assumptions we had made

| # | Assumption so far | What we found | Effect on conclusions |
|---|---|---|---|
| 1 | Nifty tests used data "from 2000" | Yahoo's Nifty starts **Sep 2007**, so the old tests had 19 years, not 26. Replaced with NSE data from **Jul 1990** (36 years). | Hurst strengths rise (20-week 0.69 → 1.46) but are still far from any bar. Verdict unchanged. |
| 2 | A named cycle must beat the "strict bar" built from every period between 8 weeks and a third of the sample | That bar is harsher than needed for a cycle named in advance. Rebuilt a **local bar**, just the window around each Hurst period (2.50, 2.18, 1.85, 1.58). | Still none pass (1.46, 1.17, 1.07, 1.04). The failure isn't caused by an unfair bar. |
| 3 | Cycles are fixed-length waves (what a spectrum looks for) | Hurst himself said cycles stretch and shrink. Tested spacing of actual lows directly: 71 lows after 10% falls, 19 lows after 20% falls. | Lows are **less** regular than random paths (p 0.98 for "more regular"). They cluster: crashes come in bunches. |
| 4 | Cycles live in **price** | Tested **volatility** too. Peaks at ~126 weeks (2.4 yrs, ratio 3.06) and ~205 weeks (3.9 yrs, 2.85) vs strict bar 3.19. | Near miss only. Volatility regimes are the closest thing to a rhythm, but not a reliable clock. |
| 5 | Calendar and Moon tests on 2007+ data were enough | Rerun on 36 years with exact moon phases from an ephemeris (the old test used an average month). | Still nothing for Moon, month-of-year or Sell in May. |
| 6 | An effect found in the full sample is real | Split every hit into 1990–2007 and 2008–2026. | Removed the Wednesday effect (1990s settlement cycle) and Jupiter–Saturn (2008+ only). Turn-of-month passed. |
| 7 | Slow-planet effects can be tested day by day | Saturn retrograde looked like calmer markets (p 0.008), but slow planets sit in similar months for years. After removing each year-month's own average: p 0.64. | It was a few calm or stormy years lining up with Saturn's timing, not Saturn. |
| 8 | Turning-point rules don't depend on our cut-offs | Reran Gann tests at 5%, 10% and 20% swings. | One p = 0.036 (Square of Nine, 20% swings) out of 15 tries: what chance gives. |
| 9 | Nulls for turning-point patterns can shuffle dates | Shuffling breaks the market's own structure. Used **block-bootstrapped price paths** (same returns, same clustering) with the same swing rule. | Every Gann pattern appears just as often in random paths. |
| 10 | Index P/E is a stable series | NSE moved index P/E to consolidated earnings in **Apr 2021**, lowering it. P/B and dividend yield also drift with India's rising ROE and buybacks. | P/B and dividend yield are better guides than P/E; read "cheap/dear" against recent history, not 1999. |

## 2. Patterns in Nifty price movement (1990–2026)

- **Growth:** price +13.2% a year (12.8% year-end to year-end); daily moves average ±1.51%; 53% of days are up.
- **Fat tails:** kurtosis 9.2. Days like 18 May 2009 (+17.7%), 23 Mar 2020 (−13%) and 1992 are far more common than a bell curve allows.
- **Short-term momentum:** daily returns carry over slightly (autocorrelation +0.08, about 7× its error). Weekly +0.06, monthly +0.09.
- **Longer-term pull-back:** yearly autocorrelation −0.28 (only 37 years, so not significant): big years tend to be followed by weaker ones.
- **Volatility clusters strongly:** today's size of move predicts tomorrow's (0.29) and still shows a year later (0.08). This is the main rhythm in the data.
- **Bull and bear legs (20% rule):** 18 of each. Median bull: +75% over 11 months. Median bear: −32% over 6 months. Falls are faster than rises.
- **Trend filters:** above the 200-day average the Nifty returned 14.5% a year with daily moves of 1.36%; below it, 9.6% with 1.77%. The return gap is not significant (p 0.62), but **risk is clearly lower above the average**.
- **Turn of the month:** the last trading day plus the first three earn 0.145% a day more than other days (0.175% in 1990–2007, 0.116% since 2008). It's 20% of trading days carrying an outsized share of the gains. This is the one calendar effect that holds up. A likely cause is month-end money flows (salaries, SIPs, fund inflows) rather than any cycle.
- **Elections (9 results days):** the 20 days after averaged +4.4% (from −10% in 2004 to +22% in 2009). Too few to test.

## 3. W.D. Gann and other market forecasters

Gann's main timing claims, tested on 141 turns (10% swings), with 5% and 20% swings as checks:

| Gann rule | What was measured | Nifty | Random paths | p (one-sided) |
|---|---|---|---|---|
| Time counts (30, 45, 60, 90, 120, 144, 180, 225, 270, 315, 360 days) | Share of turn-to-turn gaps within ±3 days of a count | 21.5% | 20.4% | 0.27 |
| Anniversaries | Turns within ±7 days of a whole number of years after an earlier turn | 4.2% | 4.2% | 0.51 |
| Seasonal dates (equinoxes, solstices) | Turns within ±4 days | 10.6% | 9.7% | 0.36 |
| Fibonacci time (0.382, 0.618, 1, 1.618, 2.618) | Ratio of consecutive swing durations within 5% | 12.2% | 12.0% | 0.47 |
| Square of Nine price levels | Distance of turn prices from 45° levels (0 = on a level, 0.25 = random) | 0.246 | 0.250 | 0.38 |

The time counts look "right" about one time in five, but random paths hit just as often. With 11 counts and ±3 days of tolerance, a fifth of all calendar days land near *some* Gann count. That's why these rules feel convincing on a chart.

**Benner cycle** (1875; "buy" in hard-times years, "sell" in good-times years): buying at the end of 1993/2002/2012/2023 and selling at the end of 1999/2007/2016/2026 earned 6.0%, 41.2%, 8.5% and 5.6% a year, against 12.8% for all years. One great window (2003–07) and three below average.

**Not tested, with reasons:**
- **Elliott waves:** wave counts are fixed after the fact, so there's no rule to test in advance.
- **Bradley siderograph:** a weighted sum of the same planetary aspects tested below, all of which show nothing on their own.
- **Hurst:** see section 1.

## 4. Astrological cycles: Sun, Moon and the planets

Positions for each trading day at 10:00 IST, in both tropical and sidereal (Lahiri) zodiacs. Each test compares the Nifty with the planet's timeline slid out of step, which keeps the market's own calm and stormy spells intact.

**Returns and volatility (24 tests):** no effect survives.

| Cycle | Return difference (%/yr) | p | Comment |
|---|---|---|---|
| Near new moon vs near full moon | +11.6 | 0.31 | Same sign as the folklore, not reliable |
| Moon phase (8 parts) | n/a | 0.48 | |
| Mercury retrograde (19% of days) | −3.9 | 0.70 | |
| Venus retrograde | +1.9 | 0.93 | |
| Mars retrograde | −5.7 | 0.67 | |
| Jupiter retrograde | +0.5 | 0.96 | |
| Saturn retrograde | +6.1 | 0.38 | Lower volatility p 0.008, but 0.64 after the year-month control |
| Jupiter's sidereal sign (12) | n/a | 0.29 | 36 years = 3 Jupiter orbits |
| Saturn's sidereal sign (12) | n/a | 0.45 | 36 years = 1.2 Saturn orbits: untestable in practice |
| Rahu's sidereal sign (12) | n/a | 0.95 | |
| Jupiter–Saturn angle (8 parts of the ~20-year cycle) | n/a | 0.09 | Only in 2008+; 0.45 after the year-month control |
| Eclipse window (±3 trading days) | −4.6 | 0.74 | |

**Turning points (10% swings) within 5 days of an event:**

| Events | Share of turns near one | Random | p |
|---|---|---|---|
| Eclipses (127) | 7.8% | 10.5% | 0.88 |
| Mercury stations (230) | 12.1% | 19.0% | 0.99 (fewer than random) |
| Mars stations | 3.5% | 2.8% | 0.36 |
| Jupiter and Saturn stations | 11.3% | 11.0% | 0.50 |
| Slow-planet aspects (Jupiter to Pluto) | 16.3% | 13.8% | 0.21 |
| Sun–Saturn aspects | 19.9% | 17.5% | 0.26 |
| New and full moons | 70.9% | 74.4% | 0.80 |

Planetary cycles themselves are real: the solar cycle (area 10) is the clearest cycle in the project. What doesn't hold up is the link from planets to Nifty prices.

### Upcoming planetary dates (Dec 2026 – Dec 2027)

Listed because they were asked for. **The tests above found no market effect around events like these.**

| Date (IST) | Event |
|---|---|
| 29 Nov 2026 | Uranus trine Pluto |
| 6 Dec 2026 | Rahu enters Makara (sidereal) |
| 11 Dec 2026 | Saturn turns direct |
| 13 Dec 2026 | Jupiter turns retrograde |
| 10 Jan 2027 | Mars turns retrograde |
| 25 Jan 2027 | Jupiter re-enters Karka (sidereal, retrograde) |
| 6 Feb 2027 | Solar eclipse (annular) |
| 10 Feb – 3 Mar 2027 | Mercury retrograde |
| 1 Apr 2027 | Mars turns direct |
| 3 Apr 2027 | Jupiter trine Saturn (first pass) |
| 13 Apr 2027 | Jupiter turns direct |
| 3 Jun 2027 | Saturn enters Mesha (sidereal) |
| 11 Jun – 5 Jul 2027 | Mercury retrograde |
| 15 Jun 2027 | Uranus trine Pluto |
| 26 Jun 2027 | Jupiter enters Simha (sidereal) |
| 12 Jul 2027 | Jupiter trine Saturn (second pass) |
| 2 Aug 2027 | Solar eclipse (total) |
| 10 Aug 2027 | Saturn turns retrograde |
| 10 Sep 2027 | Jupiter square Uranus |
| 7 – 28 Oct 2027 | Mercury retrograde |
| 20 Oct 2027 | Saturn re-enters Meena (sidereal, retrograde) |
| 27 Nov 2027 | Jupiter enters Kanya (sidereal) |
| 24 Dec 2027 | Saturn turns direct |

The full list for 1990–2032 (5,780 events: phases, eclipses, stations, sign changes, aspects) is in `out/planet_events.csv`.

**Accuracy:**
- Dates are accurate to the day.
- Eclipses come from Sun, Moon and shadow geometry, penumbral lunar eclipses included, and match NASA's catalogue for 2016–2030 ([`tests/test_ephemeris.py`](../tests/test_ephemeris.py)).
- **Eclipse fix, 26 Dec 2026.** The tests above used an older rule that missed 44 lunar eclipses in 1990–2032, mostly penumbral (194 eclipses now, 150 before). NSE's 1990– file is no longer on disk, so [`eclipse_recheck.py`](eclipse_recheck.py) reran the same tests on the Sensex (1997–) and the Yahoo Nifty (2007–), with both lists. With the full list the eclipse-window effect shrinks: Sensex −10.1 → −2.0 %/yr (p 0.46 → 0.86), Nifty −13.5 → −2.6 (p 0.36 → 0.83). Turns near eclipses stay at chance: Sensex 14.3% vs 13.5% random, p 0.48; Nifty 8.5% vs 13.7%, p 0.94. The verdict stays **No**. The Cycle Court and sector studies were rerun too, and no verdict changed.
- Diwali dates match published dates to within a day.

## 5. Valuation: the signal that isn't a clock

| Valuation at the start → Nifty total return per year after | 1 yr | 3 yrs | 5 yrs |
|---|---|---|---|
| P/E correlation (95% range) | −0.40 (−0.69 to −0.08) | −0.44 (−0.76 to 0.04) | −0.47 (−0.81 to 0.04) |
| P/B correlation | −0.44 (−0.71 to −0.10) | −0.53 (−0.70 to −0.36) | −0.65 (−0.82 to −0.48) |
| Dividend yield correlation | +0.69 (0.55 to 0.78) | +0.79 (0.57 to 0.90) | +0.67 (0.35 to 0.87) |

- **5-year returns by starting P/E:**
  - Cheapest fifth (P/E 11.7–16.7): 27.6% a year
  - Middle fifths: 10.6–14.6% a year
  - Dearest fifth (25.0–39.6): 13.1% a year
- **Honest caveats:**
  - Only 4.5 separate 5-year periods.
  - Much of the strength comes from the very cheap 1999–2003 start.
  - For start dates from 2012 on, the 3-year correlations shrink: P/B −0.26, dividend yield +0.38, P/E even +0.16.
- **No look-ahead version:** ranking today's P/B only against its own past, the cheapest third went on to earn 18.2% a year over 3 years, against 12.2% for the dearest third (correlation −0.25).
- **Now (27 Nov 2026):**
  - P/E 20.9: 50th percentile since 1999
  - P/B 3.14: 27th percentile
  - Dividend yield 1.33%
  - That reads as neutral to slightly cheap against its own history. Part of the low P/B reading is the long-term drift noted in assumption 10.

## 6. Where to go next

1. **Add an India page to the dashboard** with these results, replacing the 2007+ Nifty claims with the 1990+ versions.
2. **Turn of the month:** check it net of costs, and on Nifty futures and Bank Nifty, before treating it as usable.
3. **Volatility regimes:** the 2.4- and 3.9-year volatility peaks just miss the strict bar. Test them on other emerging markets (and against the US) before reading anything into them.
4. **Valuation:** add earnings yield vs 10-year G-sec yield (the bond yield must be sourced separately), and a P/B adjusted for ROE to deal with the drift.

*Research tool, not trading advice.*
