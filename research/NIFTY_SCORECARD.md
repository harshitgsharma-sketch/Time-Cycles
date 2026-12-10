# Nifty 50 scorecard: what works, what doesn't, what's untested

*Every Nifty test from this project in one place. Data: NSE daily closes 3 Jul 1990 – 27 Nov 2026 (8,852 days); month-end P/E, P/B, dividend yield and total return from 1999.*

**Sources:**
- the Time Cycles dashboard (`dashboard/`)
- the 36-year deep dive ([NIFTY_FINDINGS.md](NIFTY_FINDINGS.md))
- the calendar study (`nifty-calendar/`)
- the period-pattern study (`period-patterns/`)

Numbers come from `research/out/*.json`.

**How "works" is judged:**
- **Works:** passes after correcting for running many tests, and goes the same way in both 1990–2007 and 2008–2026.
- **One era only:** passes after correction, but only one era carries it.
- **Near miss:** raw p < 0.10, but doesn't survive correction (or an obvious explanation removes it).
- **Doesn't work:** no different from chance.

About 165 tests in all.

---

## ✅ Works

| # | Pattern | Key number | Notes |
|---|---|---|---|
| 1 | **Turn of the month** (last trading day + first 3) | +0.17% a day vs +0.02% on other days; adjusted p = 0.02 | Both eras. These 20% of days earned ~65% of the Nifty's gain since 1990. Survives with expiry days removed. Most likely month-end money flows (salaries, SIPs, fund inflows) |
| 2 | **Valuation → next 3–5 years** (P/B and dividend yield) | P/B vs next 5-yr return r = −0.65 (95% range −0.82 to −0.48); dividend yield vs next 3-yr r = +0.79 | Weakening: for start dates 2012–2023, P/B −0.26 and dividend yield +0.38. Without look-ahead: cheapest third of P/B earned 18.2%/yr over 3 years vs 12.2% for the dearest. Now (27 Nov 2026): P/B 3.14 (27th percentile), P/E 20.9 (50th). **The only survivor of 29 multi-year signals** (`nifty-long-run/`): walk-forward valuation gate (yield + P/B) green → next 3 yrs median +20.6%/yr, all starts up, worst +12.0%/yr; red → +8.4%/yr, 9% of starts lost money. Gate was green May–Oct 2026, neutral now (0.63) |
| 3 | **Volatility clusters** | Today's move size predicts tomorrow's (correlation 0.29), still visible a year later (0.08) | Tells you *risk*, not direction. Storms bunch together, calm returns |
| 4 | **Mondays move more** | Average Monday move 1.16% vs 1.00% on other days; adjusted p = 0.001 | Both eras. A Monday return covers the weekend's news. Risk, not direction |
| 5 | **Below the 200-day average = rougher ride** | Daily moves 1.77% below vs 1.36% above | Clear risk difference. The return gap (14.5% vs 9.6% a year) is *not* significant (p = 0.62) |

### Facts, not cycles (descriptive, solid)

| Fact | Number |
|---|---|
| **Holding time is the edge** (`nifty-horizons/`) | Share of month-end starts that ended up: 57% after 1 month, 70% after 1 year, 87% after 3, 94% after 5, 99% after 10 (worst 10-year result −10.5%, from Mar 1992). Median ~11–12% a year at every horizon; only the spread narrows |
| Longer periods end up more often | 55% of weeks, 57% of months, 61% of quarters, 76% of years end higher. Drift builds up; noise partly cancels |
| Falls are faster than rises | 18 bull runs: median +75% over 11 months. 18 bear markets: median −32% over 6 months |
| Fat tails | Kurtosis 9.2: days like 18 May 2009 (+17.7%) and 23 Mar 2020 (−13%) are far more common than a bell curve allows |
| Market lows bunch together | 71 lows after 10% falls are *less* evenly spaced than random paths (spread 0.84 vs 0.66): crashes come in clusters, not on a clock |
| Long-run growth | Price +13.2% a year since 1990; 53% of days up |

---

## 🟠 One era only (passed, then faded)

| Pattern | Era | Key number |
|---|---|---|
| Daily momentum (today's move carries into tomorrow) | 1990–2007 | Correlation 0.11 then; 0.02 since 2008 (not significant), −0.03 since 2015. Typical of older, thinly traded index data |
| Weak Mondays, strong Wednesdays | 1990–2007 | Wednesday +0.26%/day then. Linked to the old weekly settlement cycle; gone since 2008 |
| Streaky weeks (fewer up/down switches than coin flips) | 1990–2007 | Runs test adjusted p = 0.035; not since 2008 |
| Bigger moves around the Union Budget | Before 2008 | Moves 30% bigger in the ±5-day window overall; no effect since 2008 |
| Day after monthly expiry | 2008–2026 | Mostly turn of the month. With turn-of-month days removed: adjusted p = 1.0 for returns |

---

## 🟣 Near misses (worth watching, not usable)

| Pattern | Key number | Why it doesn't count |
|---|---|---|
| **March low, April rebound** (`seasons-turns/`) | Nifty: 13 of 71 swing lows in March vs 5.7 expected; 6 yearly lows vs 2.9. Weeks 11–12 −1.25% and −0.82%, then week 13 +1.55%. Replicated in 19 stocks chosen in advance: April − March +4.9 points (p = 0.014) | Episodic: carried by sell-offs that ended in March (2008–09, 2020, 2024, 2026); without 2008 and 2020 p = 0.21, median year +0.2 points |
| **Big 12-month rallies partly given back** (`nifty-horizons/`) | After the best fifth of 12-month runs (+33% or more) the next 12 months averaged −1% a year (54% up); after the worst fifth +21% (71% up). Same in both eras | p = 0.03, adjusted 0.06; likely the valuation effect seen through prices |
| Crash-heavy year → better next 3–5 years (`nifty-long-run/`) | Negative skew of last year's daily moves: lowest fifth +13.7%/yr over the next 5 vs +9.6% for the highest | p = 0.07 vs random paths; first half only |
| Volatility cycles of ~2.4 and ~3.9 years | Strength 3.06 and 2.85 vs bar 3.19 | Just below the bar |
| Week containing the turn of the month is the best week | Week 1 +0.79% vs ~0% for weeks 2–4; raw p = 0.009 | The daily turn-of-month effect seen again, not a new cycle |
| Last 5 days of a quarter | +0.18%/day vs +0.04%; raw p = 0.03 | Adjusted p = 0.13; only 1990–2007 |
| A big year tends to be followed by a weaker one | Correlation −0.27 (35 years) | p = 0.12; too few years |
| Year ending in 3, 7, 9 strong; ending in 8 weak | p = 0.09 | 3–4 years per digit; driven by 2008/2009 |
| Q1 → rest of year (inverse) | Correlation −0.34; raw p = 0.03 | Adjusted p = 0.31 |
| Saturn retrograde = calmer market | Raw p = 0.008 | Gone after adjusting for year and month (p = 0.64): coincident calm years |
| Jupiter–Saturn angle | p = 0.09 | Only since 2008; gone after the year-month adjustment (p = 0.45) |

---

## ❌ Doesn't work

### Time cycles
| Idea | Key number |
|---|---|
| Hurst cycles: 20-week, 40-week, 18-month, 54-month (1990–2026) | Strengths 1.46, 1.17, 1.07, 1.04 vs fair bars 2.50, 2.18, 1.85, 1.58 |
| Hurst projections predicting lows (out of sample) | Caught 15% of lows vs 25% by chance |
| Regular spacing of market lows | Lows less regular than random (see Facts) |

### W.D. Gann and other forecasters
| Idea | Nifty vs random | Adjusted p |
|---|---|---|
| Gann time counts (30…360 days) | 21.5% vs 20.5% of turn gaps | 1.0 |
| Anniversaries | 4.2% vs 4.2% | 1.0 |
| Equinox and solstice dates | 10.6% vs 9.8% of turns | 1.0 |
| Fibonacci time ratios | 12.2% vs 11.9% | 1.0 |
| Square of Nine price levels | 0.246 vs 0.249 (0.25 = random) | 1.0 |
| All of the above at 5% and 20% swings | 1 hit in 15 tries, as chance predicts | – |
| Benner cycle years | Beat the average in 1 of 4 windows | – |

### Sun, Moon and planets (31 tests, none survive)
- Returns, and size of moves, by:
  - new vs full moon (and 8 moon phases)
  - eclipse windows
  - Mercury, Venus, Mars, Jupiter or Saturn retrograde
  - Jupiter, Saturn or Rahu sidereal sign
  - Jupiter–Saturn angle
- Market turns near:
  - eclipses
  - Mercury, Mars, Jupiter and Saturn stations
  - slow-planet aspects
  - Sun–Saturn aspects
  - new and full moons

### Calendar
| Idea | Key number |
|---|---|
| Month of the year | Adjusted p = 1.0 (also on monthly bars: p = 0.61) |
| Sell in May (Nov–Apr vs May–Oct) | Adjusted p = 1.0 |
| December, April (new fiscal year) | Adjusted p = 1.0 |
| Diwali (±5 trading days) | Adjusted p = 1.0 |
| Pre-Budget run-up | Adjusted p = 1.0 |
| Monthly expiry day, expiry week | Adjusted p = 1.0 |
| Weekly expiry day (2019–) | Adjusted p = 0.24 |
| First 5 trading days of the month | Adjusted p = 0.31 |
| First vs second half of the month | Adjusted p = 1.0 |
| Results season, first 5 days of a quarter, month within the quarter, quarter of the year | Adjusted p = 0.82–1.0 |
| January barometer | Correlation +0.03 |
| Lok Sabha election cycle | p = 0.52 (only 6–9 years per position) |

### Period to period (weekly, monthly, quarterly, yearly bars)
None of the following predicts the next period at any scale (all adjusted p ≥ 0.19):
- follow-through
- after an up vs a down period
- after 2–3 periods in a row
- after the biggest moves
- 3-, 12-month and 4-quarter trends
- whether moves build up over longer horizons (variance ratios 0.79–0.99, all p ≥ 0.79)
- first 5 days → rest of the month
- first month → rest of the quarter

### Broad lens: how weeks, months, quarters and years relate (`nifty-horizons/`)
| Idea | Key number |
|---|---|
| Correlation with 1–52 weeks, 1–24 months, 1–12 quarters, 1–5 years later | No lag passes once all lags are counted (strongest: year to next year −0.34, p = 0.11) |
| Lookback (1–60 months) × horizon (1–36 months) map | Long-horizon corner −0.27 vs −0.09 for shuffled data (p = 0.26); the extra is from 2008–2026 only |
| Which calendar months move together within a year | Strongest pair Mar–Nov −0.46, p = 0.33 over 66 pairs |
| Which quarters move together within a year | Strongest Q1–Q2 −0.40, p = 0.12 over 6 pairs |
| First half of the year → second half; second half → next first half | +0.06 (p = 0.73); −0.19 (p = 0.29) |
| After a big 3 years → next 3 years | Best minus worst fifth −7% a year, p = 0.51 |

### Best/worst periods and turning-point timing (`seasons-turns/`)
| Idea | Key number |
|---|---|
| Same best/worst months in both eras | Best: Dec, Jul, Feb; worst: Oct, Mar, May. Rank correlation between eras −0.34 (p = 0.87): the order doesn't repeat |
| Same best/worst weeks of the year in both eras | Rank correlation −0.06 (p = 0.68) |
| Month of each year's low / high | p = 0.35 / 0.89 vs random paths |
| Month of the quarter holding each quarter's low / high | p = 0.69 / 0.18 |
| Part of the month holding each month's low / high | p = 0.09 / 0.18; adjusted 1.0 |
| Month of 10% swing highs | p = 0.24 |

### 3–5 year signals (`nifty-long-run/`, 24 wild ideas, none survive)
Scored on the next 3- and 5-year return; price signals checked against 500 random paths with no multi-year memory, others against rhythm-keeping shuffles; Holm across 24.
| Idea | Key number |
|---|---|
| 10-year return, distance from the 5-year average (mean reversion) | Look strong (−0.62, −0.34) but random paths give −0.29 and −0.16; p = 0.24 and 0.46 |
| Distance below the all-time high | Green months did +28.9%/yr over 5 yrs, but from 5 episodes; score equals random paths (p = 0.98) |
| Last 12 months (fractal echo at 5×), shape echo tests | p = 0.10; shape echo p = 0.92 |
| Pattern twins (3-year shape matched to history, with stretching) | p = 0.89; if anything anti-predictive |
| Best-fitting 2–8 year sine cycle, projected | p = 0.75 |
| Three-year "market words" (Down / Modest / Up) | p = 0.61 |
| Volatility, crash days, two-state panic model | p = 0.32, 0.24, 0.46 |
| Overnight minus daytime (2007 on) | 3-yr r = +0.59 but p = 0.11, under 3 separate periods |
| Trend efficiency, movement since high, breakout, round-number ladder, visibility graph | p = 0.45–0.75 |
| Election cycle, Jupiter–Saturn, lunar node (18.6 yr), sunspots (11 yr) | p = 0.53–0.78 |
| P/E, CAPE-5, earnings growth | P/E near miss (p = 0.02, corrected 0.06, gone for starts after Jun 2010); CAPE-5 p = 0.09; growth p = 0.68 |

### Sentiment and trend
| Idea | Key number |
|---|---|
| Buy when India VIX is high | Next-quarter returns, p = 0.10 |
| 12-month trend filter (monthly) | 13.0% vs 9.2% a year, p = 0.66 |
| US bond volatility (MOVE) above 100/120 → Nifty falls; MOVE turns down → rally ([MOVE_INDEX.md](MOVE_INDEX.md)) | No vs days with the same prior Nifty move: turn → next 20 days +1.4% vs +1.0% (p 0.57). Worked only since 2017 (+2.8%, raw p 0.04), the reverse in 2007–2016. MOVE moves *with* Nifty sell-offs (ρ −0.27) but doesn't lead them |

---

## ⬜ Not yet tried

Proposed, ranked by how promising and how cheap each is:

| Idea | Data | Why it might work |
|---|---|---|
| Overnight vs daytime returns, with the US close (daily/weekly) | Yahoo opens (have, 2007 on) + S&P (cached) | Tried only at 3–5 years (no). In many markets most gains come overnight |
| Hindu calendar: Pitru Paksha, Navratri, Dhanteras, Akshaya Tritiya, tithis | Planet calculator (have) | Many investors act on these dates |
| Round numbers (24,000, 25,000) and expiry-day pinning to strikes | Have | Psychological levels and options hedging |
| Bubble signatures (LPPL) before 1992, 2000, 2008, 2020 | Have | Physics-style model of accelerating bubbles |
| Breadth, dispersion and correlation among the 50 members | Member prices (Yahoo) | Narrow rallies and correlation spikes come before sell-offs |
| Large caps leading mid and small caps | NSE indices | News reaches big stocks first |
| FPI flows, rupee, crude, US yields | NSDL + cached | Global money and India's import bill |
| RBI policy days, GDP and inflation releases | Public calendars | Scheduled news we haven't tested |
| Cricket results, monsoon rainfall, air pollution, Google searches | Public sources | Behavioural and macro shocks |
| Distance from the 52-week high; time to recover after 10/20/30% falls | Have | Anchoring; turns crash history into odds |
| Wavelets (cycles that come and go), rolling Hurst and entropy at short horizons | Have | Regime model and fitted cycles tried at 3–5 years (no) |
| Chart-image models; one combined model with 2022–2026 locked away | Have | Analogues tried at 3–5 years (no) |

---

## Assumptions corrected along the way

- **Multi-year mean reversion is partly arithmetic.** With overlapping 3–5 year windows, a trending random walk already shows a 10-year-return vs next-5-years correlation of about −0.29. Test against random paths, not against zero.
- **Data span.** The old Nifty tests said "2000–now" but Yahoo's data starts Sep 2007. Replaced with NSE data from 1990.
- **The bar.** A fairer bar for named cycles was added. Nothing passed either way.
- **Era checks.** Each result is now checked in both eras; that removed the Wednesday, daily-momentum and Budget effects.
- **Seasonal confounds.** Slow planets sit in similar months for years, so they are now checked after adjusting for year and month. That removed Saturn and Jupiter–Saturn.
- **Overlaps.** Day after expiry overlaps turn of the month; checked separately.
- **Tiny samples.** Yearly tests now use each possible slide of the signal once, so p-values can't be overstated.
- **Weekend sessions.** Special Saturday/Sunday sessions (e.g. Muhurat) no longer distort weekday tests.

*Research tool, not trading advice.*
