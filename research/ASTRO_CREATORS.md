# Financial astrologers: who they are, what they claim, and whether any of it is usable

*Run 5 Dec 2026. Code: [`astro_claims.py`](astro_claims.py). Raw numbers: [`out/astro_claims.json`](out/astro_claims.json). Method: the [`youtube-channel-insights`](../.claude/skills/youtube-channel-insights/SKILL.md) skill. The repo's earlier planetary tests are in [NIFTY_FINDINGS.md §4](NIFTY_FINDINGS.md).*

*Deep dive on month-to-years claims: [ASTRO_LONG.md](ASTRO_LONG.md).*

**Short answer: no.** Across 20 channels, nothing these creators teach has held up when tested on the Nifty. That covers the 24 planetary tests already in the repo and the 3 new ones below. Their dated public calls checked here went 0 for 3, with 1 still open and so far going the wrong way. The one practitioner who published his own backtest found win rates of 46–54%, which is a coin flip.

## Who was studied

YouTube was searched for 16 phrases (English and Hindi: "financial astrology", "share market jyotish", "nakshatra stock market", "Mercury retrograde stock market", "Bradley siderograph" and others). The channels that came up most often, plus the field's best-known names, were inventoried, and their method and forecast videos were read through the transcript panel.

| Creator | Channel | Reach | Videos | Method |
|---|---|---|---|---|
| **Ray Merriman** (MMA Cycles) | @MerrimanMarketAnalyst | 10k subs | 494 | Cycles plus "geocosmic critical reversal dates" (CRDs) from planetary aspects and stations; weekly column |
| **Prashant Kapoor** (AstroKapoor) | @AstroKapoorcom; on Ranveer Allahbadia's show (566k views) | Large | 3,600 | Vedic mundane astrology: transits of Jupiter, Saturn, Rahu and Ketu for markets, gold and sectors |
| **Naresh Kumar** (Astro Naresh) | @AstroNaresh | 178k subs | 2,200 | Weekly Nifty, gold and silver outlooks from transits; Mercury retrograde "reverses the trend" |
| **Anil Parashar** | @AstroStocks | 45k subs | 2,000 | Weekly Nifty/BankNifty "advance view" from transits; personal-chart trading "yogas" |
| **Harshubh Shah** | @Astroisking; on Vijay Thakkar's channel (329k views) | Large | 157 | Moon cycles and nakshatras; Mercury retrograde dates |
| **Prof. Krish Murali Eswar** (KP astrology) | Astro Learn (@astrolearn_app) | 160k–430k views per video | 373 | KP (Krishnamurti) sub-lord system; Rahu-in-nakshatra crash windows |
| **Kaalabiravaa** | @FinancialAstro | 11k subs | 208 | Ketu nakshatra history, an "18/19-year cycle", planet degrees turned into price levels |
| **Groww More** | @growwmore1205 | – | 825 | Moon nakshatra and pada for daily Nifty/BankNifty direction; published a 10-year backtest |
| **Bramesh** (Gann & Astro) | @GannPriceTimeAnalysis | – | 1,300 | Gann plus astro: Bayer's rules (Venus heliocentric latitude), hora time cycles |
| **Ashish Mehta** | @AshishMehtaAstro | – | 1,600 | "59 days of Mercury" market alerts (105k views) |
| Daily Nifty astro-prediction channels | Shani Astro Vigyan (14k), BANKNIFTY ASTRO PREDICTION (16k), EARN FROM NIFTY (20k), AstroStock Prediction | 1k–20k | 300–2,100 each | Next-day direction from the Moon's nakshatra and KP sub-lords |
| **Sama** (The Financial Astrologer) | @TheFinancialAstrologer | 9k subs | 72 | Western astrology for Bitcoin and US stocks; paid newsletter |
| **Margo Amala** | @MargoAmala | 2k subs | 95 | "Astro Edge" system: lunar cycles, Saros, outer planets |
| **Jonathan Evans** | @itsjonoe | 3k subs | 328 | Bradley siderograph, zodiac calendar turn dates |
| **Olga Morales** (Astrology for Gann Traders) | @OM618 | 13k subs | 129 | Gann plus Western astrology: decans (Hasbrouck), eclipses on the NYSE chart, Gann's years ending in 7. Tested separately in [OLGA_MORALES.md](OLGA_MORALES.md): no |
| **Dr. Jai Madaan** | @JaiMadaanLadyofFortune (no market videos); market calls as a guest on CNBC Awaaz, Zee Business, Malkansview | 1.4M subs | 1,400 | Samvat-year name and chart, calendar-year numerology, transits; Samvat/annual calls scored in [JAI_MADAAN_CALLS.md](JAI_MADAAN_CALLS.md) |
| **Christeen Skinner, Arch Crawford, Andrew Pancholi** | Interviews on other channels (Cosmic Connections, Nadiya Shah) | – | – | Planetary cycles, Crawford's dated "crash windows", Pancholi's Market Timing Report |

Instagram and LinkedIn can't be browsed signed out. The search results point to the same people, plus the viral Benner chart, which was already tested here and failed.

## What they claim, and what the repo has already tested

| Claim | Who uses it | Result here |
|---|---|---|
| New/full moon, Moon phase | Harshubh Shah, Margo Amala, Merriman | **No** (p 0.31–0.48, 36 years) |
| Mercury retrograde changes the trend | Astro Naresh, Ashish Mehta, Harshubh Shah | **No**: return p 0.70; *fewer* 10% turns near Mercury stations than random |
| Venus/Mars/Jupiter/Saturn retrograde | Most | **No** (p 0.38–0.96) |
| Jupiter, Saturn, Rahu sidereal signs (transits) | AstroKapoor, Anil Parashar, KP | **No** (p 0.29–0.95) |
| Eclipses and Saros | Margo Amala, Merriman | **No**: fewer turns near eclipses than random |
| Planetary aspects as turn dates (the CRD idea) | Merriman, Crawford, Pancholi | **No**: turns near slow-planet and Sun–Saturn aspects are no more common than chance (p 0.21–0.26) |
| Bradley siderograph | Jonathan Evans | Its components show nothing on their own; not tested as a sum |
| Gann date counts, Square of Nine | Bramesh, Kaalabiravaa | **No** |

## New tests run today

**1. Moon nakshatra decides the day's direction (Groww More, Kaalabiravaa, the daily-prediction channels). No.**
The Moon's sidereal nakshatra (27 parts, Lahiri) was computed for every trading day.
- Nifty 2007–2026: daily returns don't differ across nakshatras (F 0.75, p 0.81 against the nakshatra calendar shifted at random).
- Sensex 1997–2026: F 0.48, p 0.98.
- The practitioner's version, picking the 9 best nakshatras from the first half and trading only those days in the second half, did *worse* than the other days: −4.4 basis points a day on the Nifty and −12.8 on the Sensex (p 0.84 and 1.0).

The spread between the "best" and "worst" nakshatra (+21 vs −16 bp/day) is what 27 groups of noise look like. Groww More's own 10-year backtest shows win rates of 46–54%.

**2. Bayer's Venus rule: big moves when Venus's heliocentric latitude is near 0° or 3° (Bramesh). No.**
These days make up 15% of all days. The move on the day and the next was 1.01× normal on the Nifty (p 0.39) and 0.98× on the Sensex (p 0.69). The examples in the video were picked after the fact.

**3. Dated public calls checked against the Nifty. 0 for 3, 1 still open and going the wrong way.**

| Who | Call | What happened | Verdict |
|---|---|---|---|
| Prashant Kapoor (AstroKapoor), Sep 2025 | Market "starts to boom" after about 23 Nov 2025 | 26,068 → 23,719 six months later (−9%); low −14% | **Wrong** |
| Prof. Krish Murali Eswar (KP), Jun 2026, ~320k views | Nifty falls 30% (worst case 70%) between 4 Aug 2026 and 12 Apr 2027 | From 24,774: worst −10.3% (8 Oct); now 25,699 (+3.7%) | **Not yet**; window open to Apr 2027 |
| Naresh Kumar (Astro Naresh), first made Sep 2025, repeated Nov 2026 | A long worldwide fall starts 16 Nov 2026; "no question" of a green candle that day | 16 Nov closed **up** (25,144 → 25,291); +2.2% since | **Wrong so far** |
| Kaalabiravaa, 15 Nov 2026 | Ketu pattern: Nifty all-time high in November, then a 30–40% rally | November high 26,151, below the 26,329 record | **Wrong** |

Note that two of these creators called opposite moves for the same months (KP: a crash; Kaalabiravaa: a big rally). Merriman's weekly column scores itself: "all-time highs ... in our highlighted geocosmic time band of October 7th through 15th". The bands are a week wide and come several times a year, so hits are guaranteed often enough. A fair test needs his full list of dated CRDs, which is in paid reports.

## Is there any substance we can use?

Nothing astrological. What's worth keeping is outside the astrology:

1. **Their own numbers argue against them.** Groww More's 46–54% win rates and Merriman's week-wide bands are the clearest admissions that the signal is noise.
2. **Planetary cycles are real; their market effect isn't.** The solar cycle is the clearest cycle in this project (area 10), but no planetary timeline lines up with Nifty returns, volatility or turning points across 27 tests.
3. **A possible contrarian sentiment gauge, untested:** the most viral astrology videos are crash calls (KP's Aug 2026 call drew 320k+ views, AstroKapoor's 2026 crash videos 40k–480k). Spikes in views of "crash" videos may track retail fear, like put/call or VIX. Testing this would need a view-count history, which YouTube doesn't publish, so it's low priority.
4. **The tracking itself is useful.** The scorer ([`creator_calls.py`](creator_calls.py)) and the call table above can keep checking new dated claims as they come up. Astrology claims are unusually easy to score because they come with exact dates.

## Caveats

- Most Indian channels are in Hindi; transcripts were read as YouTube's auto-captions (Hindi) or auto-translated English.
- Daily astro-prediction channels (thousands of next-day calls) weren't scored one by one. The nakshatra test covers the rule most of them use, on 30 years of data.
- Merriman's, Crawford's and Pancholi's full dated forecast lists are behind paywalls, so their exact dates weren't scored.
- The KP crash window is still open until 12 Apr 2027.
