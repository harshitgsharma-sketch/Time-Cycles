# Financial astrology at the 1-month to multi-year scale: a deep dive

*Run 5 Dec 2026. Code: [`astro_long.py`](astro_long.py). Raw numbers: [`out/astro_long.json`](out/astro_long.json). This follows the channel survey in [ASTRO_CREATORS.md](ASTRO_CREATORS.md). That page covered every kind of astrology claim; this one goes deep on the slow-planet claims about the next month to the next few years, and leaves out daily and weekly trading content.*

## The short version

- **13 rules** were taken from the creators' own long-horizon videos. Each was tested on **155 years of US stocks (1871–2026)**, the Sensex (1997–) and the Nifty (2007–), against the next 1, 3, 6 and 12 months. **None holds up.** Counted one episode at a time, no rule's "bearish" months were followed by falls more often than ordinary months (best p 0.14). Nothing survives a correction for testing 13 rules.
- **Why their "research" looks convincing:** 86% of all months since 1871 have at least one of these bearish combinations active. Before every 20% fall in the S&P it was 88%, the same rate. Go back to any crash and a combination will be there. That is how the "33 years of research" and "this combination preceded 2008" videos are built.
- **India's data makes it worse.** Indian indices have only one great crash in the sample, 2008, so a rule that happened to be on in 2008 looks perfect. Example: *Rahu in Dhanishta nakshatra*. On the Sensex and Nifty its only episode was 2008: −31% over 6 months, and an 88% chance of a 20% fall. That's p ≈ 0 on a naive test. Across 8 earlier episodes in 155 years of US data, the market rose after 6 of 8. Its live episode (Aug 2026 – Mar 2027) has so far fallen 10% and then recovered.
- **Dated long-horizon calls: 2 right, 4 wrong, 3 open and going the wrong way.** The two hits were the easy kind: "the market will race in 2025" in a rising year, and "May 2026 is dangerous", when May fell 1.9%.
- **Is there anything usable?** Nothing astrological. One rule (Saturn's 15-year "rally half") traces the real 15–20-year bull and bear eras in US stocks. But its phase was picked as the best of 12 after the fact, and those eras are already captured by valuation, which is this repo's one long-horizon signal that works.

## The creators studied in depth

Whole channels were inventoried and the long-horizon videos read through the transcript panel. Hindi videos were read in Hindi or YouTube's English auto-translation.

| Creator | Channel inventory | Long-horizon material read | Signature long-horizon claims |
|---|---|---|---|
| **Naresh Kumar (Astro Naresh)** | 1,431 videos (82 members-only); 434 on markets; ~60 long-horizon | "33 years of research" (Apr 2025), "Jupiter in Ketu's nakshatra: 2008-like crash" (Jul 2025, Nov 2025, Sep 2026), "6-year great depression" (Oct/Nov 2025), "10 years of research: Saturn retrograde and Metal Nifty" (Jun 2025), long calls for 2025–26 | 6/8 sign links (*shadashtak*) between Jupiter, Saturn, Mars and Ketu bring falls; malefics in mutual kendras bring falls; a Jupiter–Saturn conjunction brings a bear year; Saturn retrograde lifts base metals |
| **Prashant Kapoor (AstroKapoor)** | 3,600 videos; ~15 market-crash/outlook videos with 40k–480k views | "Stock Market Crash 2026?" (Aug 2026, 186k views), "Will 2008 repeat in 2026?", "Angarak yog 2026" | Rahu in Dhanishta, Jupiter in Ketu's nakshatra, 6/8 malefic links; Mars with Rahu (*Angarak yog*) brings turmoil; 20–40% fall in Oct–Nov 2026 |
| **Prof. Krish Murali Eswar (KP astrology)** | Astro Learn, 373 videos; crash videos with 160k–430k views | "Nifty 50 crash?", "KP astrology predicted a crash: was he right?" | Rahu entering Dhanishta (Aug 2026) starts a 30–70% fall to Apr 2027 |
| **Ray Merriman & Giani Depoce (MMA)** | 494 videos (weekly columns since 2019) | Saturn–Neptune conjunction 2026, long cycles, weekly "geocosmic" windows | Outer-planet aspects (Saturn–Neptune, Saturn–Uranus, Jupiter–Uranus) set the theme of the year; regime changes and supply shocks |
| **Christeen Skinner** | Financial Universe (weekly "Solar Notes") and talks | "World Affairs 2026 to 2032" | The solar cycle, outer-planet cycles, eclipses as triggers (Aug 2026 "AI bubble" eclipse) |
| **Margo Amala** (with Giani Depoce) | 95 videos | "Outer Planets & Market Timing 2026" | Jupiter-and-beyond cycles set the trend of a year or several |
| **Andrew Pancholi** | Market Timing Report channel | "Gold, war and the 250-year cycle" | Cycles of 45 to 250 years, mixing planetary and historical cycles |
| **Sulabh Jain (Chariot Palmistry)** | 30k-view video | "Stock Market 2026–2028: crash cycle" | A 30-year Saturn cycle: 15 years of rally from Saturn's entry into sidereal Libra, 15 of consolidation from its entry into Aries (next: Jun 2027) |
| **Kaalabiravaa** | 208 videos | "History repeats on star change", "Ketu pattern" | An 18/19-year Rahu–Ketu cycle (the nodal cycle) |

## The rules and the results

Each rule becomes an on/off state for every month, from planet positions on the 15th (Lahiri sidereal for Vedic rules, tropical for Western ones). Two tests were run:

1. **All months:** returns over the next 6 months when the rule is on versus off, against the same on/off calendar rotated to random start dates.
2. **One observation per episode:** was the market down 6 months after the rule switched on, more often than after an ordinary month?

The second is the sturdier test. The first overstated a "Saturn retrograde lifts copper" effect (see below).

| Rule (claimed direction) | Source | S&P 1871–: next 6 m on / off | Episodes followed by a fall (base 37%) | Sensex/Nifty |
|---|---|---|---|---|
| Jupiter in a Ketu nakshatra (bearish) | Naresh, Kapoor | +3.4% / +2.3% | 29% of 62 (p 0.92) | Looks bearish (−2.5% vs +6.1%) but rests on 2008 |
| Rahu in Dhanishta (bearish) | KP, Kapoor | −0.3% / +2.5% | 25% of 8 (p 0.86) | **One episode, 2008**: −31% |
| Jupiter–Saturn 6/8 (*shadashtak*) (bearish) | Naresh, Kapoor | +1.1% / +2.6% | 39% of 51 (p 0.41) | Opposite: +10.6% vs +4.9% |
| Saturn–Ketu 6/8 (bearish) | Naresh | +4.2% / +2.1% | 40% of 42 (p 0.36) | Opposite |
| Mars–Saturn 6/8 (bearish) | Naresh | +4.2% / +2.1% | 34% of 170 (p 0.83) | Opposite |
| Saturn in a kendra to Rahu–Ketu (bearish) | Naresh | +2.1% / +2.5% | 43% of 77 (p 0.16) | Opposite (13% of 15) |
| Mars with Rahu, *Angarak yog* (bearish) | Kapoor | +1.8% / +2.5% | 43% of 96 (p 0.14) | Opposite (+13% vs +5%) |
| Jupiter–Saturn conjunction (bearish) | Naresh | +2.5% / +2.4% | 36% of 11 (p 0.62) | 3 episodes |
| Saturn–Neptune hard aspect (bearish) | Merriman, Skinner | +4.1% / +2.0% | 22% of 46 (p 0.99) | Mixed |
| Saturn–Uranus hard aspect (bearish) | Merriman, Skinner | +0.3% / +2.9% | 43% of 49 (p 0.23) | Not in India; the US gap was −4.5 pts in 1871–1948 and −0.5 since |
| Jupiter–Uranus hard aspect (bearish) | Merriman | +2.1% / +2.5% | 40% of 80 (p 0.31) | Opposite |
| Saturn retrograde (bearish for stocks) | general | +2.4% / +2.4% | 37% of 150 (p 0.54) | No |
| Saturn's 15-year "rally half" (bullish) | Chariot Palmistry | +4.2% / +0.7% (12 m p 0.03) | 5 episodes | Sensex opposite, Nifty with |

**Two that needed a second look:**

- **Saturn retrograde lifts metals (Astro Naresh: "7 of 10 years Metal Nifty rose").**
  - Nifty Metal: +5.5% vs +4.5% over 6 months (p 0.26); relative to the Nifty, nothing.
  - Copper since 1960 looked strong on the all-months test (+4.1 pts over 3 months, p < 0.01). But comparing each retrograde stretch with the direct stretch that follows it, copper did better in only 58% of 62 cycles (p 0.25). That's positive in the 1960s, 1970s and 2000s booms, negative in the 1980s, 1990s and 2010s.
  - Aluminium, nickel, zinc, lead, tin and iron ore show nothing.
  - "7 of 10 years up" is about what metals do in most years anyway. The research has no base rate.
- **Saturn's 15-year halves.**
  - S&P rally halves: +5.3%, +1.8%, +9.1%, +14.6% and +12.5% a year (1893–1909, 1923–39, 1952–68, 1982–98, 2011–27).
  - Consolidation halves: −1.5%, +6.1%, +1.4% and +0.7% a year.
  - That looks good, but the creator's phase (start in Libra) is the best of the 12 possible starting signs, and the opposite phase is the worst. So it was chosen after seeing the chart. There are only 5 cycles, and the pattern is the well-known 15–20-year secular bull/bear rhythm, which valuation explains (CAPE, P/B).
  - Its live call, a 15-year consolidation from mid-2027, happens to match what today's high valuations imply. It adds nothing that the valuation gate in [nifty-long-run](../nifty-long-run/) doesn't already say.

## Dated long-horizon calls, checked against the Nifty

| Creator | Made | Call | What happened | Verdict |
|---|---|---|---|---|
| Astro Naresh | Apr 2025 | "Jupiter at double speed: the market will race in 2025" | +12.0% to Dec 2025 | Right (in a rising year) |
| Astro Naresh | Apr 2025 | "33 years of research": crash again from October 2025 | Worst −9.3% by Mar 2026 | Wrong (close: a 10% fall would have counted) |
| Astro Naresh | Sep 2025 | Be careful in October–December 2025 | +6.2% | Wrong |
| Astro Naresh | Oct 2025 | May 2026 is the most dangerous month | −1.9% in May | Right (mild) |
| Astro Naresh | Jul 2025, Nov 2025, Sep 2026 | 2008-like crash Nov 2026 – Mar 2027; start of a 6-year depression | +11.5% since 30 Oct 2026 | Open, going the wrong way |
| AstroKapoor | Sep 2025 | Boom after ~23 Nov 2025 | −9.0% six months later | Wrong |
| AstroKapoor | Aug 2026 | Big crash in Oct–Nov 2026, 20–40% | +15.6%; worst −1.7% | Wrong |
| KP (Krish Murali Eswar) | Jun 2026 | 30% fall, Aug 2026 – Apr 2027 | Worst −10.3%; now +3.7% | Open, going the wrong way |
| Chariot Palmistry | Jul 2026 | Crash at the end of 2026 | Worst −6.9%; now +7.7% | Open, going the wrong way |

Note that the same windows get opposite calls. Kaalabiravaa called a November 2026 all-time high and a 30–40% rally ([ASTRO_CREATORS.md](ASTRO_CREATORS.md)), while Naresh, Kapoor and KP called a crash.

## What can be learned or used

1. **Nothing in the astrology itself.** Thirteen long-horizon rules from the most-watched practitioners, plus the 24 short-horizon and 3 daily tests done earlier, produce no usable signal. Planetary cycles are real; their link to market returns is not.
2. **A diagnostic worth keeping:** before trusting any "it preceded every crash" claim, ask what share of *all* periods the condition covers. Here it was 86%. The same check applies to non-astrological claims (Gann dates, cycle windows).
3. **Watch for single-episode fits in Indian data.** With one great crash (2008) since 1997, any rule that happened to be on in 2008 looks perfect. Long US history (1871–) is the right place to test slow cycles.
4. **The one pattern with substance, the 15–20-year bull/bear eras,** comes from valuation, not Saturn, and the repo already uses valuation.
5. **Tracking continues:** the three open calls (Naresh to Mar 2027, KP to Apr 2027, Chariot Palmistry to Feb 2027) are in `astro_long.py`. A rerun after April 2027 settles them.

## Caveats

- Rules were turned into tests from how the creators describe them. Practitioners combine several factors case by case ("not all combinations were present in 2008, but similar ones"). That flexibility is exactly what makes them untestable in their own form; the single rules above are their most-cited building blocks.
- Sidereal positions use the Lahiri ayanamsa and the mean lunar node, as in [`ephemeris.py`](ephemeris.py). Orbs (8° for aspects, 15° for the Jupiter–Saturn conjunction) are common practice but were not tuned.
- Indian data starts in 1997 (Sensex) and 2007 (Nifty). The NSE 1990 file used elsewhere isn't in this checkout.
- Paid newsletters (Merriman's annual forecast book, Skinner's and Pancholi's reports) hold their full dated forecasts; only their public videos were used.
