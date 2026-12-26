# Scoring our own 2025–26 forecasts: the Google Drive research folder

*Run 26 Dec 2026, prices to 24 Dec 2026. Forecasts: [`drive_forecasts/forecasts.csv`](drive_forecasts/forecasts.csv). Event calendar: [`drive_forecasts/listed_events.csv`](drive_forecasts/listed_events.csv). Code: [`drive_forecasts.py`](drive_forecasts.py). Raw numbers: [`out/drive_forecasts_scored.json`](out/drive_forecasts_scored.json). Prices: Yahoo daily close, high and low, split/bonus adjusted ([`fetch_stocks.py`](fetch_stocks.py); Engineers India, Vindhya Telelinks and Yes Bank are fetched by the script itself); Nifty 50 from ^NSEI.*

Before this repo existed, the same five stocks were studied in a shared Google Drive folder (Aug 2024 – Mar 2026): Amara Raja Energy & Mobility, Castrol India, DCB Bank, Gulf Oil Lubricants and Symphony. Three more (Engineers India, Vindhya Telelinks, Yes Bank) appear in a set of stock decks from an Aug–Sep 2024 internship. That work used Gann time cycles, planetary "governing planets" by sector, FFT cycles, a "10-model" forecast table, drawdown-and-recovery rules, and a planetary-event calendar. Much of the 2025–26 part was written with a chat assistant. This page scores every forecast in it that had a date and has since come due.

## The short version

**82 forecasts: 11 right, 60 wrong, 11 still open.** The 2024 decks did best: 7 of their 15 resolved calls came true, and their corrections were more often right than their rallies. Everything after them got worse.

| Group | Made | Forecasts | Right | Wrong | Open |
|---|---|---|---|---|---|
| 2024 internship decks: Gann cycles and planets, 8 stocks | Aug–Dec 2024 | 19 | 7 | 8 | 4 |
| "10 models" yearly high/low and month, Amara Raja 2025–26 | May 2025 | 44 | 0 | 44 | 0 |
| May 2025 "live signals": buy after deep drawdowns, 5 stocks | May 2025 | 12 | 2 | 7 | 3 not yet reached |
| Amara Raja cycle roadmap | Mar 2026 | 7 | 2 | 1 | 4 |
| **All** | | **82** | **11** | **60** | **11** |

The planetary-event work fails earlier than any test of its effect: **only 4 of the 44 event dates it listed for 2025–2030 are real** (within 3 days of the actual event). Checked against those real dates as well as the listed ones, the stocks' turning points don't cluster near events.

- **2024 decks: rally calls were a coin flip, correction calls better.** Of six "new bullish cycle" calls, two worked: DCB Bank (+64%) and Engineers India (+58%). Symphony (−68%), Gulf Oil (−23%), Castrol (−23%) and Yes Bank (−18%) fell. The six together lost 1.7%, about what the Nifty did (−2% to −3% over the same dates). The calls for a *fall* came true: Engineers India "may correct till 160 to 120" (it reached ₹147), Amara Raja "shall come to the rest level of 1100-1050" (Jan 2025), and Vindhya "may show correction" (it went far below the forecast ₹1,600 low, to ₹975). None of the upside price targets (Amara Raja ₹1,780, Gulf Oil ₹2,000, Vindhya ₹3,230) has been reached.
- **The "10 models" table was made up.** In each year the ten models' highs go up in steps of exactly ₹100 (2,000, 2,100 … 2,900 for 2025), and so do their lows. The consensus said Amara Raja's 2025 low would be ₹2,000, double the ₹1,035 it traded at the day the table was made. Even the part of 2025 that had already happened was wrong: the high (₹1,220) and the low (₹832) were both in before the table was written. The median error across all 44 numbers was +159%, and none came within 10%. The high or low month was right 2 times out of 44, against about 3.7 for random guessing.
- **Buy signals after deep drawdowns: 1 of 5 worked.** DCB Bank rose 44% and regained its 2019 high (by ₹0.89, on 25 Nov 2026). The other four fell 10% to 59% while the Nifty rose about 1%. Bought in equal amounts, the five lost 14.5%.
- **The March 2026 roadmap's two hits** were "the stock will grind sideways-to-down" (−9.8% to date, while the Nifty rose 9%) and "2026 → breakout attempt" (a close of ₹970 in August, read generously as a test of the ₹950–1,000 zone). Its one sharp call, "bounce around ₹750 to ₹850" for the rest of 2026, broke within two weeks. Price spent 70% of the time outside that band.

## 1. The 2024 internship decks (Aug–Dec 2024)

Source: nine slide decks (`ARE & M`, `Castrol Ind`, `DCB Bank`, `ENGINEERSIN`, `GULFOILLUB`, `SYMPHONY_`, `VINDHYATEL`, `YES BANK REPORT`, `YES BANK ANALYSIS`), dated 11 Aug – 8 Dec 2024 by their file times. The method in all of them: a sector's "governing planets" (Mars for autos, Jupiter and Mercury for banks), that planet's conjunctions and oppositions, Gann fans and 9-year/3-year time cycles, plus a fundamentals slide. The stock entry for each call is the last close on or before the deck's date. `YES BANK ANALYSIS` has no dated forecast. Most decks were last saved in late September 2024, near the Nifty's top, which is why the Nifty column is negative.

| Stock (deck date) | Forecast (their words, shortened) | Result |
|---|---|---|
| Yes Bank (11 Aug 2024) | "Minor change in trend around 01 October 2024" | **Wrong.** No swing high or low within 5 trading days (they occur near 65% of days anyway) |
| | "Temporary top around 01 December 2024" | **Right, but cheap.** A swing high on 9 Dec 2024; 65% of days are that close to one |
| | 9-year bullish cycle to 2030–31; "view invalid below 15.90" | **Wrong so far.** −17.8% (Nifty +3.7%); closed below ₹15.90 on 23 Oct 2026. The wider stop of ₹10.75 still holds |
| Amara Raja (8 Dec 2024) | "Shall come to the rest level of 1100-1050" | **Right.** Below ₹1,100 on 10 Jan 2025 (and far lower later: ₹672) |
| | "Targets of 1780, 2600 & 4000 within next 12-18 months" | **Wrong.** Best close after the deck ₹1,323 |
| | "The top shall be seen around 01 Feb 2027" | Open |
| Castrol India (1 Oct 2024) | New bullish major cycle since Dec 2023 | **Wrong.** −22.6% (Nifty −2.0%) |
| | "Can reach the price of 1000 by 2029" | Open (₹189 now; needs ×5.3) |
| DCB Bank (28 Sep 2024) | Consolidation "till next Mars cycle (Jan 2025)", then "major upsides" | **Right.** It fell 7% over the next 6 months, then rose: +64.1% to date (Nifty −3.4%) |
| Engineers India (29 Sep 2024) | "Has topped out and may correct the valuation till 160 to 120" | **Right.** ₹212 to ₹147 by Mar 2025 (below ₹160 on 28 Jan 2025) |
| | Major bullish cycle "valid if positive price action till 2027" | **Right so far.** +57.5%, at a record ₹334 on 24 Dec 2026 |
| Gulf Oil (16 Sep 2024) | "New bullish cycle which is expected to give 500% returns" | **Wrong so far.** −22.8% (Nifty −0.4%) |
| | First cycle target ₹2,000 | Not reached (best ₹1,442) |
| Symphony (29 Sep 2024) | "Seems to have entered the new bullish cycle … could be a multibagger event" | **Wrong.** −68.4% (Nifty −3.4%) |
| Vindhya Telelinks (27 Sep 2024) | "May show correction"; "can form a low near 1600" | **Wrong on the level.** It fell to ₹975 (Mar 2026), 39% below the forecast low |
| | Monthly Bollinger lower band "within next 8-10 months" | **Right.** Touched in Jan 2025 |
| | Then "targets of 3230 & 5100" | Not yet (best ₹2,956, Oct 2026) |

**Lesson:** the decks read the past cycle lengths correctly and so caught the 2024–25 correction in several stocks. Their bullish half ("a new major cycle has begun") was right for 2 of 6 stocks. The planetary part never made a claim that could be checked alone: each deck says the stock "has always given prior indications" at its planet's events, from charts, without counting misses.

## 2. The 10-model table (Amara Raja, made 19 May 2025)

Source: `Future predictions by 10 models.xlsx` (Summary and All models sheets), the output of the folder's forecasting-pipeline note. Price that day: ₹1,035.

| Year | | Consensus forecast | Actual (intraday) | Error | Range across the 10 models |
|---|---|---|---|---|---|
| 2025 | High | ₹2,600 in Sep | ₹1,220 on 1 Jan | +113% | ₹2,000–2,900 |
| 2025 | Low | ₹2,000 in Mar | ₹832 on 7 Apr | +140% | ₹1,200–2,100 |
| 2026 | High | ₹3,400 in Oct | ₹1,017 on 12 Aug | +234% | ₹2,700–3,600 |
| 2026 | Low | ₹2,550 in May | ₹670 on 30 Mar | +281% | ₹1,900–2,800 |

The "time cycle" model was the least wrong (+44% to +184%) because it was first in the ₹100 ladder, not because of its method. Its August 2026 high month and the "log regression" model's March 2026 low month are the two month hits.

**Lesson:** a model has to start from the price on the day it is run. Every number here was at least 15% above the ₹1,035 price of the day, including the lows. Tables like this, where a chat assistant "ran" ten models without code, should be treated as made up unless the code and its output are kept.

## 3. May 2025 "live signals" (drawdown-and-recovery rule)

Source: the `Buy low _ Sell high strategy.docx` notes per stock and Symphony's `Trading strategies.docx`. The rule is to buy after the deepest fall between multi-year highs and sell at the next high. Every past trade in those notes was a winner, but they only list falls that recovered (survivorship). Entry is the last close on or before the date of the note.

| Stock | Signal (their words, shortened) | Entry | Price 24 Dec 2026 | Return | Nifty, same dates | Implied target |
|---|---|---|---|---|---|---|
| Amara Raja | "Prime candidate for a bullish reversal trade" | ₹1,035 (19 May 2025) | ₹698 | **−32.5%** | +1.3% | +88% in 6–12 months (₹1,782 by Mar 2026): missed, best close ₹1,089. Prior high ₹1,715: not reached |
| Castrol India | "Potential candidate for reversal" | ₹211 (16 May 2025) | ₹189 | **−10.4%** | +1.0% | +60% within a year (₹334): missed, best ₹229. Prior high ₹275: not reached |
| DCB Bank | "High-conviction reversal setup" | ₹140 (15 May 2025) | ₹202 | **+44.1%** | +0.9% | Prior 5-year high ₹240.75: **reached** 25 Nov 2026 (₹241.64) |
| Gulf Oil | "Keep it on a close watch for potential bullish positioning" | ₹1,251 (19 May 2025) | ₹1,070 | **−14.5%** | +1.3% | Prior high ₹1,478: not reached |
| Symphony | "May be entering a new breakout phase" | ₹1,260 (22 May 2025) | ₹511 | **−59.4%** | +2.7% | The breakout level ₹1,263 was lost the same day and never regained |

After 12 months: Amara Raja −14%, Castrol −14%, DCB +29%, Gulf Oil −26%, Symphony −45%.

**Lesson:** "it fell a lot, so it will recover" made 1 winner out of 5. The backtests behind it counted only recoveries that already happened, so they always look perfect. The repo's own tests of drawdown and reversal rules ([STOCKS_RESULTS.md](STOCKS_RESULTS.md), [NIFTY_FINDINGS.md](NIFTY_FINDINGS.md)) found no such edge.

## 4. The March 2026 Amara Raja roadmap

Source: `AI analysis.docx` (15 Mar 2026; entry ₹773.70 on 13 Mar). This mixed a 5.3-year "super-cycle", a 17.6-month FFT cycle and the election cycle. It contradicts itself: one part calls the stock a "major bullish cycle … structurally positive well into 2027 or 2028", and another calls the same moment "deep winter accumulation … grind sideways-to-down".

| Forecast | Result |
|---|---|
| Rest of 2026: "bounce around ₹750 to ₹850" | **Wrong.** Broke on 27 Mar 2026 (low close ₹672 on 30 Mar, high ₹970 on 11 Aug). Only 30% of closes were inside the band |
| 2026: "grind sideways-to-down" | **Right.** −9.8% to 24 Dec, while the Nifty rose 9.2% |
| "2026 → breakout attempt" | **Right, generously.** Closed above ₹950 on 11 Aug 2026 (best ₹970) and fell back |
| Next 12–18 months: support ₹650–720, resistance ₹950–1,000 | Holding (all closes ₹672–970 so far; open to Sep 2027) |
| Next 2–3 years: range ₹650–1,000 | Holding (open to Mar 2029) |
| "The absolute bottom will form between January and October 2027" | Open |
| "2027 → strong rally", target ₹1,400–1,800 | Open |

The two "holding" ranges are wide: ₹650–1,000 is ±21% around the entry price, about one year's normal swing for this stock. They will be scored when their windows close.

## 5. The planetary-event calendar

Sources: `Major events 2025-2030.docx` (6 May 2025), `Turning Points vs Planetary Events.docx`, `Planetary Event Return Summary (AREM).xlsx` (13 May 2025) and the `All events with dates.xlsx` sheets they drew on.

### 5a. Most of the dates are wrong

Each listed event was matched to the nearest real one. "Earth–X conjunction/opposition" and "Saturn–Sun conjunction" accepted *either* a Sun–X conjunction or opposition, in case "Earth" meant a heliocentric view. Planet events come from [`ephemeris.py`](ephemeris.py) (PyEphem). Eclipses come from the same file; its eclipse detection is checked against NASA's catalogue in [`tests/test_ephemeris.py`](../tests/test_ephemeris.py).

**4 of 44 are within 3 days.** These are the solar eclipses of 12 Aug 2026 and 2 Aug 2027, the lunar eclipse of 17 Aug 2027, and Mars on 11 Jan 2026 (real 9 Jan). A sample of the rest:

| Listed | Event | Nearest real event | Off by |
|---|---|---|---|
| 29 Mar 2025 | Earth–Mars conjunction | Mars opposition 16 Jan 2025 | 72 days |
| 29 Mar 2025 | Jupiter–Saturn opposition | none (they were square in Jun 2025) | – |
| 7 Sep 2025 | Earth–Saturn opposition | 21 Sep 2025 | 14 days |
| 29 Oct 2025 | Solar eclipse | 21 Sep 2025 | 38 days |
| 15 Nov 2025 | Earth–Jupiter conjunction | Jupiter opposition 10 Jan 2026 | 56 days |
| 20 Nov 2025 | Lunar eclipse | 7 Sep 2025 | 74 days |
| 5 Feb 2026 | Saturn–Sun conjunction | 25 Mar 2026 | 48 days |
| 21 May 2026 | Jupiter–Uranus conjunction | none (the last was Apr 2024) | – |
| 17 Sep 2026 | Lunar eclipse | 28 Aug 2026 | 20 days |
| 27 Nov 2026 | Earth–Jupiter conjunction | Jupiter opposition 11 Feb 2027 | 76 days |
| 23 Jul 2030 | Jupiter–Saturn conjunction | none (the next is Oct 2040) | – |

The source sheets have visible faults too. In the Earth–Jupiter sheet, rows labelled 1900, 1901… carry dates in 2025. Several sheets start every series on 2 Jan 1900. The past "turning point vs event" offsets were measured against these same sheets, so they measure nothing.

### 5b. Turning points don't cluster near events, listed or real

The claim was that highs and lows land "within ±3 days" of these events. A swing point here is a close that is the highest or lowest of the 10 trading days either side. The test covers May 2025 to Nov 2026 on all five stocks, and compares each event with the share of all days that have a swing point within 3 trading days.

| Event dates used | Event-stock pairs | With a turn within 3 days | Any day, same stocks | p (more than chance) |
|---|---|---|---|---|
| As listed | 60 | 38% | 41% | 0.72 |
| Real dates | 40 | 40% | 41% | 0.62 |

No stock is significant. The best was Symphony on real dates (5 of 8 against 39%, p 0.16), one of ten tries.

### 5c. Returns after events had the wrong sign

The return summary claimed positive average 1-month returns after every event type for Amara Raja (+2.5% to +11%). Its 1-*year* averages were +76% to +166% for every event, which only says the sample sat inside one big rally. Seven listed events with a matching row came due after it was written. All seven were followed by a 1-month fall (average −7.7% against the claimed +3.6%). On all days in the same period the 1-month average was −1.7%, and 34% of days were positive. Seven events is too few to read much into the gap, but the claimed sign failed every time.

## What was not scored

- **Open forecasts** are kept in the CSV and will score themselves when the script is rerun: the 2027 bottom, the 2027 rally to ₹1,400+, the 12–18-month and 2–3-year bands, and the three unreached prior highs. The 10-model table's 2027–2045 numbers and the 20-year scenarios (₹3,000–4,500 by 2045 and so on) weren't transcribed, as they won't be due for years. The rerun covers them through the xlsx if needed.
- **Open deck forecasts** (Amara Raja's Feb 2027 top, Castrol ₹1,000 by 2029, Gulf Oil ₹2,000 and Vindhya ₹3,230) are in the CSV too. Their 10–20-year targets (Amara Raja ₹13,000–26,000, Gulf Oil ₹6,000–13,000, Engineers India ₹1,400–1,500 by 2040, Yes Bank's market cap ×8–9) weren't transcribed.
- **No forecasts** were found in the company profile decks (`About.pdf`, `Astrological details.pdf`, `Metric.pdf`), the value-investing checklist (`Fundamental Analysis.pptx`) or the generic method notes (`Stock analysis.docx` and the two methodology notes). The astro-financial method note has a sample output table (₹160/₹95 for 2025), but it's illustrative and names no stock, so it isn't a forecast.
- Gann angle and moving-average "performance" star ratings (Symphony) have no dates or test, so there's nothing to score.

## Caveats

1. **The dates the forecasts were made** come from the Drive files' last-modified times and the "as of May 2025" wording inside them. A note edited later than written could only have had *more* information, which makes the scores generous.
2. **The year-high/low hit band (±10%)** is loose. No forecast came close enough for a tighter band to matter.
3. **The 2026 numbers are to 24 Dec 2026.** Five trading days are left, and no result here can flip unless Amara Raja triples.
4. **DCB's prior-high hit is by 0.4%** on closes. On intraday highs the 2019 peak (₹244.65) still stands above 2026's ₹243.00.
5. **I wrote the CSV.** Where a note was vague ("breakout attempt", "watch for bullish positioning"), I read it in its favour and marked the confidence low. Each row quotes the words it rests on.
