# Olga Morales (Astrology for Gann Traders): decans, Gann's sevens and two dated calls

*Run 10 Dec 2026. Code: [`decans.py`](decans.py). Raw numbers: [`out/decans.json`](out/decans.json). Method: the [`youtube-channel-insights`](../.claude/skills/youtube-channel-insights/SKILL.md) skill. Index of other astrologers: [ASTRO_CREATORS.md](ASTRO_CREATORS.md).*

**Short answer: no usable signal.** Her signature tool, the 36 decans, fails all three tests on 76 years of S&P 500 data and 19 years of Nifty data. Gann's "years ending in 7 are bear years" is the one weak hint (US p = 0.03 over 1872–2025, 0.08 after Gann's time). It rests on 9–15 years and is the opposite in India. Of her two dated calls checked, one missed (Feb 2026) and one hit (Nov 2026).

## The channel

- **@OM618**, 13k subscribers, 129 public videos (Nov 2009 – Dec 2026), none members-only, all English. An older second channel, @olgamorales8374 (1.7k subscribers), was not read. Site: astrologyforganntraders.com.au. She sells a yearly almanac ("OM's Planetary Watch") and a book on decans.
- Markets: the NYSE/S&P, Bitcoin and gold. Nothing on the Nifty.
- Three phases: 2010–2017, teaching Gann's tools (squaring price and time, planetary price lines, Wheel 24, Master cycle, eclipses, 1335 days, Shemitah); 2021–2025, Bitcoin and eclipses; 2026, almost weekly videos on long planetary cycles, decans and geopolitics/earthquakes.

## Her models

| Model | Claim | Status here |
|---|---|---|
| **Decans** (Golden Dawn rulers, after Muriel Hasbrouck 1940) | Trend changes cluster when the Sun changes decan (every ~10 days); more planets in Mars-ruled decans → volatility; more planets in Saturn-ruled decans → crashes and lows | **New, tested below: no** |
| Gann's "years ending in 7" and the 49-year square (1929, 1978, 2027) | Years ending in 7 are bear years; 2027 is a "fatal" 49th year | **New on long US data, tested below: weak** |
| Barbault's cyclic index | Low values (slow planets bunched together) mark crises: 1914–18, 1929–33, WWII, 1980s, COVID | Not tested. A handful of episodes per century; the repo's outer-planet tests ([ASTRO_LONG.md](ASTRO_LONG.md)) failed |
| Venus 8-year cycle and retrogrades | Venus retrogrades repeat every 8 years with market patterns | Venus retrograde already tested ([NIFTY_SCORECARD.md](NIFTY_SCORECARD.md)): no |
| Eclipses, eclipse squares to the NYSE natal chart | Shocks around eclipses, especially with Uranus | Eclipses already tested: no. The NYSE natal-chart call is scored below |
| Saturn/Mars hard aspects, outer-planet conjunctions (Saturn–Neptune at 0° Aries 2026) | War, depression, crashes | Already tested ([ASTRO_LONG.md](ASTRO_LONG.md)): no |
| Solstices, ingresses, Gann seasonal dates | Turns near the seasonal points | Already tested: no |
| 18.6-year lunar node, sunspots, Shemitah, 1335 days | Long time counts | Already tested: no |
| 120-year (1906 → 2026) "shocks precede panics" | A 2026 shock leads to a 2027 panic | One historical instance; not testable |

## Tests

Decans: 10° slices of the tropical zodiac from 0° Aries, ruled in Chaldean order starting with Mars. Mars rules 6, Saturn 5. Nine bodies (Sun to Pluto, no Moon), positions at about 1 pm New York.

| Test | S&P 500 (1950–2026) | Nifty 50 (2007–2026) | Holds up? |
|---|---|---|---|
| **A.** Swing turns within ±1 day of a Sun decan change (5% / 7% zigzag) | 31.4% of 442 turns vs 29.5% of all days (p 0.19) | 24.4% of 86 vs 29.3% (p 0.87) | No |
| **B.** Planets in Mars decans → next-21-day volatility (year-demeaned, circular-shift null) | corr 0.01 (p 0.75); 13.8% vol on 4+ days vs 13.5% overall | corr 0.04 (p 0.47); 17.3% vs 17.2% | No |
| **C.** Planets in Saturn decans → next-63-day return / drawdown | corr +0.03 / +0.01 (p 0.28 / 0.64): wrong sign | corr −0.09 / −0.12 (p 0.09 / 0.04) | No: one p under 0.05 out of 8 tests across the two markets, gone after a Holm correction, opposite sign in the US |
| Sun alone in a Mars decan → bigger daily moves | 69.6 bp vs 63–68 bp in other decans; ranks at p 0.10 against random sets of 6 decans | 90.6 bp vs 79–86 bp; p 0.13, and 0.38 once the 10 biggest days are dropped | No. The Sun's decan is just a calendar date, and the Mars dates happen to include mid-March 2020 and late October 2008 |

**D. Years ending in 7** (Shiller S&P price, calendar years 1872–2025):

- 15 years ending in 7 averaged **−2.0%** against **+7.1%** for the rest; 9 of 15 were down (others: 32% down). That is the worst of the ten end-digits, p 0.03 against random sets of 15 years.
- Since 1935 (after Gann wrote it): 9 years, +0.8% vs +9.5%, p 0.08.
- On the Nifty the repo found years ending in 7 *strong* (2007, 2017) ([NIFTY_SCORECARD.md](NIFTY_SCORECARD.md)).
- Fair reading: a pre-stated digit with a weak US record, carried by 1907, 1917, 1937 and 1957. Too few years for a decision. 2027 will be the 16th observation.

## Her dated calls

| Video | Call | What happened (S&P 500) | Verdict |
|---|---|---|---|
| "NYSE Shock Setup 17–26 Feb" (12 Feb 2026) | Eclipse + Uranus square the NYSE chart; shock and volatility 17–28 Feb | 6,836 → 6,879 (+0.6%); worst drop −1.4%; volatility 10.7%, below 2026's typical 12% | Miss |
| "Mars Decans: War, Global Unrest & Market Volatility, November 2026" (21 Oct 2026) | Mars-decan pile-up makes November volatile | November −3.1%, volatility 32% vs a 2026 monthly median of 12% | Hit |

Two calls cannot score a forecaster. The Mars-decan indicator behind the hit shows no effect over 76 years (test B). The November hit is best read as one lucky draw from a rule that doesn't work.

## What's worth doing next

Nothing from this channel. The decans were the one new idea, and they failed. Gann's 7-year digit only needs watching: add 2027's result when the year closes.

## Caveats

- I chose the transcripts and coded the two calls. She often names windows of "a few weeks either side", and these tests use her stated dates.
- Decan rulers follow the Golden Dawn / Hasbrouck scheme she uses. Other traditions (Vedic drekkanas) assign them differently and were not tested.
- The circular-shift null keeps each series' autocorrelation but not its link to the calendar year. Demeaning within each year handles slow-planet eras.
