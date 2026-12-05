# What the leading time-cycle creators claim, and what holds up

*Run 5 Dec 2026. Code: [`creator_cycles.py`](creator_cycles.py). Raw numbers: [`out/creator_cycles.json`](out/creator_cycles.json). Method: the [`youtube-channel-insights`](../.claude/skills/youtube-channel-insights/SKILL.md) skill, applied to the best-known cycle creators worldwide. The three Indian channels studied earlier are in [CREATOR_IDEAS.md](CREATOR_IDEAS.md) and [CREATOR_CALLS.md](CREATOR_CALLS.md).*

## Who was studied

| Creator | Where | Reach | Videos inventoried | Their cycle model |
|---|---|---|---|---|
| **David Hickson** (Sentient Trader) | YouTube @SentientTrader | 35k subs | 270 (Oct 2017 – Nov 2026), fortnightly dated S&P/Gold/BTC updates | J.M. Hurst's nominal model: nested cycles of 20/40/80 days, 20/40 weeks, 18 months, 54 months, 9 and 18 years, in 2:1 ratios; FLD (future line of demarcation) crossings for price targets |
| **Benjamin Cowen** (Into the Cryptoverse) | YouTube @benjaminjcowen, X | 1.03M subs | ~3,200; ~120 macro/cycle titles read by search | 4-year cycle, midterm-year weakness, business cycle ending in recession, yield curve, Sahm rule, political regime |
| **Larry Williams** | YouTube @ireallytrade1; Cycles TV | 62k subs | 68 | Seasonals, COT commercials, Hurst cycles ranked by fit (80-day 62%, 9-year 61%, 18-year 40%); "exogenous drivers beat price cycles"; 6.3-year inflation cycle |
| **Tom McClellan** | mcoscillator.com, StockCharts (no YouTube channel of his own: @DrThomasMcClellan is a surgeon) | – | Weekly charts | Crude oil leads the DJIA by ~10 years (±6 months); 4-year cycle lows |
| **Martin Armstrong** | YouTube @MartinArmstrongAE, blog | 56k subs | ~20 cycle titles | Economic Confidence Model: turns every 8.6 years (3,141 days), quarter-points every 2.15 years, from 1985.65 |
| **Michael Howell** (CrossBorder Capital) | Substack, LinkedIn, interviews (own YouTube 1.9k) | – | 22 updates + FSC interview | Global liquidity follows a 65-month (5.4-year) debt-refinancing cycle, fitted by Fourier in 2000 and never refitted; peaked late 2025 |
| **Raoul Pal / Julien Bittel** (Real Vision) | YouTube @RaoulPalTJM, X | 307k subs | ~25 "Everything Code" titles | Since 2008, a ~4-year debt-refinancing cycle drives ISM, liquidity and every asset |
| **Ray Dalio** | YouTube @principlesbyraydalio, LinkedIn (millions) | 3.2M subs | ~22 debt-cycle titles | Short (5–8 y) and long (50–75 y) debt cycles; the "Big Cycle" of empires |
| **Phil Anderson / Akhil Patel** | YouTube @Phil_J_Anderson, @PropertySharemarketEconomics | 7k each | ~45 | 18.6-year land/real-estate cycle: 14 years up, 4 down; next bust ~2026–27 |
| **Lars von Thienen** (Foundation for the Study of Cycles, Cycles TV) | YouTube @FSCtv | 22k subs | ~22 | Cycle scanning with the Bartels significance test; hosts most of the above |
| **Charles Nenner** | YouTube @CharlesNennerResearchCenter | 5.5k subs | 11 | Proprietary multi-cycle timing |

**Instagram and LinkedIn:** these can't be browsed without signing in, so they were covered through search. The same people dominate there (Dalio, Howell, Patel, Cowen). The most viral cycle content on Instagram is the 1875 **Benner chart** ("2026 = sell"). That was already tested here and failed (NIFTY_FINDINGS: beat the average in 1 of 4 windows). Indian cycle channels are mostly Gann date counts and 3-6-9 cycles (already rejected) plus the three channels covered earlier.

## Already tested in this repo

| Claim | Creator | Repo result |
|---|---|---|
| Presidential / 4-year cycle (Jan–Jan) | Cowen, Williams | **No** since 1871 (area 5) |
| Sell in May / month-of-year | everyone; FSC | US 1950+ close; Nifty **no** (area 5, Seasons and Turns). Lars von Thienen reaches the same view: the effect lived in 1971–89 and faded |
| Hurst nominal cycles as spectral peaks | Hickson, Williams, Nenner | **Don't clear the strict bar** vs random walks with momentum (area 5) |
| Kitchin/Juglar/Kuznets business cycles | Pal, Cowen, Dalio | **Rarely** clear the bar across economies (area 2) |
| Yield curve warns of recession | Cowen, Howell | **Yes**, the most reliable warning tested (area 4) |
| Benner cycle | Instagram/X | **No** |
| Gann counts, Saros, Moon, planets | Indian channels | **No** (NIFTY_FINDINGS) |
| Credit gap → crises | Dalio, Patel | Partly (area 3) |

## New tests run today

### 1. McClellan: crude oil leads stocks by 10 years. **No.**

The 12-month change in crude oil (World Bank, 1960–2024) against the S&P 500's 12-month change 10 years later: correlation **0.12** (p 0.14 against phase-randomised oil, which keeps oil's smoothness). The best lag in his 9.5–10.5-year window gives p 0.29, and the best lag anywhere from 0 to 15 years (7 years, r 0.22) gives p 0.40. The link exists only in the second half of the sample (r 0.22 for 1999–2026; **0.02** for 1971–1998). It's a chart overlay that has fit since the 2000s, not a stable relationship. *Caveat:* oil prices were fixed until 1973; McClellan uses data back to 1900 that isn't available here.

### 2. Armstrong: Economic Confidence Model turn dates. **No.**

There are 20 ECM dates (every 2.15 years from 26 Aug 1985) in the S&P 500's daily history. A 3-month swing high or low came within a month of the date **45%** of the time, against 35% for any date (p 0.31, with the same spacing at random phases). The next 3-month move after the date was exactly average (5.85% vs 5.85%). The ten half-cycle ("major") dates are a mix: Aug 1985, Apr 1994, Jul 1998, Nov 2002, Feb 2007 and Jan 2020 had a swing turn within a month; Dec 1989, Jun 2011, Oct 2015 and May 2024 didn't. On a base rate of 35%, six of ten is about what chance gives when the dates are spaced this way. Nifty (9 dates since 2007): 44% vs 38%, p 0.61. The move after the date was larger (11.6% vs 7.5%), but p is 0.11 on 9 dates.

### 3. Cowen (and the Stock Trader's Almanac): midterm-year low, strong 12 months after. **Yes, in the US since 1950.**

| S&P 500, 30 Sep of year → 30 Sep next year | Midterm years | Other years | Midterm years up | p (shuffled years) |
|---|---|---|---|---|
| 1872–2023 (38 midterms) | **+11.5%** | +4.8% | 74% | 0.02 |
| 1872–1949 | +3.1% | +3.6% | 53% | – |
| 1950–2023 | **+19.9%** | +6.0% | 95% (18 of 19) | – |
| **1968–2023** (after the Almanac made it public) | **+17.8%** | +6.0% | 13 of 14 | **0.006** |

Jan–Sep of midterm years is weak too: +0.3% vs +4.8% (p 0.03). This is the first calendar-cycle claim from a creator that **survives an out-of-sample check** (it kept working after it was published in 1968). It didn't exist before 1950, so it's a post-war regime, probably policy-driven (pre-election fiscal and monetary support), not a law of nature. Recent episodes are weaker: 2010 +4.6%, 2014 −2.4%, 2018 +2.8%, 2022 +17.3%.

**Live now:** 2026 is a midterm year, and the window runs from 30 Sep 2026 to 30 Sep 2027.

**It doesn't carry over to India:** the Nifty after US midterms went −18%, 0%, +5% and +15% (2010–2022), against a +11% average year. That's only 4 cases, but there's no sign of the effect.

## What to incorporate, ranked

1. **Add the midterm window to area 5 and the "Where we are now" page** (a US claim: "holds up since 1950, out of sample since 1968"), with the 2026–27 window flagged. Cost: small, because `a5_calendar.py` already has the term-year machinery. *Done (5 Dec 2026): it's on the area 5 page and the "Where we are now" page. On real total returns with a two-sided test it gives p 0.015 (1968–now), which is a near miss (0.09) after correcting for that page's eight calendar tests.*
2. **Score David Hickson's Hurst calls on the S&P 500.** *Done: see [HICKSON_CALLS.md](HICKSON_CALLS.md). 144 calls since 2018 were right 54% of the time at 1 month, against 61% for always long. His bull calls beat chance, his bear calls didn't, and there's no usable edge.* This is the best test of whether Hurst cycles work *as practised*. There are 170+ dated fortnightly updates since 2019, most with a clear direction in the title ("Turning Bearish – 25 Feb 2020", "Time For A Bullish Turn – 23 Mar 2026", "Bear Cycle Targets – 7 Apr 2025"). `creator_calls.py` already supports SPX. Read each transcript's closing view with `MODE='calls'`, code it into `creator_calls/david_hickson_calls.csv` and score it against always-long and shuffled calls. It's a large sample from the most rigorous Hurst practitioner, and he publishes his miss rate ("80 Day Cycle Results").
3. **Hurst trough-spacing test (IMPROVEMENTS a5.9).** Hickson's own numbers make it testable: the "80-day" cycle averages 68 trading days, with ±30% variation accepted. Find swing lows at several scales on the Nifty and S&P, and check whether their spacing clusters near 2:1 ratios and nominal lengths more than in random walks with momentum. A ±30% tolerance on nested 2:1 cycles may fit any random walk, which would make the method unfalsifiable. That is worth showing either way.
4. **Howell's 65-month liquidity cycle as an out-of-sample test.** He fixed the cycle in 2000 and says he never refitted it, which makes 2000–2026 a true out-of-sample period. That needs his published phase dates (peaks/troughs). The Capital Wars Substack has them; FRED is blocked here, so his index itself isn't available. Test the S&P and Nifty 12-month returns by phase of the fixed sine.
5. **18.6-year land cycle across countries (IMPROVEMENTS a7.4).** Patel and Anderson give dated busts (1990–91, 2007–08, next 2026–27). BIS property prices for ~20 countries would show whether real-house-price peaks bunch at 18-year spacing more than red noise allows. It's also live: their bust date is now.
6. **Method borrowings, no new data needed:**
   - The **Bartels test** (FSC) as a second cycle-significance check next to our noise-band test; it measures how consistently a cycle's phase repeats.
   - **Rolling in-sample windows** (FSC's "Sell in May lived 1971–89" point) = IMPROVEMENTS a5.6. Show every calendar effect in 18-year rolling windows.
   - Larry Williams' point that **exogenous drivers beat price cycles** matches this repo's own conclusion: what survives is valuation, flows (turn-of-month) and the yield curve.

Not worth testing: Dalio's long-term debt cycle and Big Cycle (50–250 years, a handful of cases), political-regime returns (Cowen; 4–6 regimes, tiny samples), Nenner's proprietary cycles (not published) and Benner (done).

## Caveats

- **Look-elsewhere:** the midterm result was picked from a family of calendar windows that the creators found in-sample. The out-of-sample 1968+ check is what makes it credible; the pre-1950 null result is a reminder that it's a regime.
- **Shiller prices are monthly averages**, so "30 Sep" means the September average. Yahoo extends Shiller after Sep 2023.
- The oil series starts in 1960, and the first 13 years carry almost no information.
- ECM dates use 1985.65 + k × 2.15 years. Armstrong sometimes cites slightly different day-level dates; a few days don't change ±1-month hits much.
- Transcripts were read in extract mode (cycle passages only) for 11 videos. Channel inventories used titles. No members-only content was needed: none of these channels gate method videos.
