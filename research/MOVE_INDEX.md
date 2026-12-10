# US bond volatility (MOVE index): does it time the Nifty?

*Run 10 Dec 2026. Code: [`move_index.py`](move_index.py). Raw numbers: `out/move_index.json`. Data: Yahoo daily closes, ^MOVE (Nov 2002 –), Nifty 50 ^NSEI (Sep 2007 – 10 Dec 2026, 4,718 days) and Sensex ^BSESN (Nov 2002 –, 5,927 days) as a longer check.*

The idea comes from **Indraanil Guha** ([@IndraanilGuha](https://www.youtube.com/@IndraanilGuha), 31K subscribers, ~76 long videos 2024–2026), studied with the [`youtube-channel-insights`](../.claude/skills/youtube-channel-insights/SKILL.md) skill. He times the Nifty with US macro and bond-market signals rather than cycles: the Fed funds peak and first cut, yield-curve inversion, the Fed's reverse repo balance, credit spreads, and the **MOVE index** (implied volatility of US Treasuries, the bond market's VIX). His claims about MOVE (videos of Oct–Dec 2026):

- MOVE and the Nifty are "mirror images": they move inversely.
- Above **100** bond volatility is very high, above **120** dangerously high; spikes bring Nifty drawdowns.
- When MOVE turns decisively down from a spike, the Nifty rallies strongly. He credits this reading with catching the Apr 2025 rebound and the Nov 2026 "melt-up".

He also sells a market-timing product (AlphaSIP®) that uses this signal.

## The short version

| Claim | Verdict | Key number |
|---|---|---|
| **MOVE and the Nifty move inversely** | **Yes, at the same time.** It describes the past, it doesn't predict | 20-day changes: Spearman ρ −0.27 (Nifty), −0.18 (Sensex), p < 0.01 |
| **MOVE spike above 100/120 → Nifty falls** | **No, if anything the opposite.** After the first close above 120 the Nifty averaged +6.5% over 60 days vs +3.0% on matched days (p 0.12) | 12 tests (both indices), none significant; 9 of 12 go the wrong way |
| **MOVE turns down after a spike → Nifty rallies** | **No over 2007–2026.** Next 20 days +1.4% vs +1.0% on matched days (p 0.57); next 60 days +3.8% vs +2.9% (p 0.58) | 25–50 episodes |
| …in the recent era only (2017–) | **A hint, the era he's seen.** After a turn from above 100: +2.8% over 20 days (p 0.04 vs 2017– matched days; Sensex p 0.055). But in 2007–2016 the same signal was followed by −0.3% (Sensex −0.6%) | Doesn't survive correction for the 24 recent-era tests |
| **Rising MOVE (past 20 days) → weaker Nifty (next 20 days)** | **Near miss.** Right sign, beyond the Nifty's own past move | −0.13 SD per SD, p 0.05 (Nifty); halves p 0.08 and 0.29; Sensex p 0.15 |

**Bottom line:** MOVE is a good *description* of global risk-off days: when US bond volatility jumps, the Nifty is usually falling at the same time. It is not a usable *timing* signal. Spikes did not lead to further falls, and the "turn down → rally" rule only worked in the 2017–2026 era, which is where the creator's three-year chart and examples come from. In 2007–2016 the same rule fired repeatedly during 2008–2011 and the rallies didn't follow. This is the same pattern as the FII-short and VIX tests in [POSITIONING.md](POSITIONING.md) and [NIFTY_SCORECARD.md](NIFTY_SCORECARD.md): once you compare with days after a similar sell-off, the indicator adds little.

**Current reading (10 Dec 2026):** MOVE 84 (54th percentile of the past two years), down from 106 on 20 Nov. His "turn down from above 100" condition has been on since late November. The recent-era hint says that's mildly bullish for the next month; the full history says it's noise.

## Method

- **Timing:** MOVE is a US close, so each Indian trading day uses the last MOVE value dated *before* it. Returns are Nifty log returns from that day's close over 5, 20 and 60 trading days.
- **Thresholds are his** (100 and 120) and the turn uses a plain 20-day average. Nothing was tuned. MOVE was above 100 on 28% of days and above 120 on 14%, mostly in 2008–2009 and 2022–2024.
- **Events:**
  - *spike*: the first close above the level;
  - *turn*: MOVE closes below its 20-day average after being above the level at some point in the last 20 days.
  - No new event of the same kind until the horizon has passed.
- **Nulls (5,000 draws):**
  - *random*: the same number of days drawn from all days;
  - *matched*: days drawn with the same mix of prior-20-day Nifty return quintiles (past-only percentiles). Bond-volatility spikes come with global sell-offs, so this asks whether MOVE adds anything beyond "the Nifty already fell".
- **Holm correction** across the 12 event tests per index. Halves: 2007–2016 and 2017–2026; the recent-era p uses a null drawn from 2017– days only.
- **Lead regression:** next 20-day Nifty return on the past 20-day log change in MOVE, with and without the Nifty's own past 20-day return, all standardised; Newey-West standard errors (lag 20) for the overlapping windows.

## Results: event tests, Nifty 50

| Event | Level | Horizon | n | Mean | Up | Matched days | p (matched) | 2007–16 | 2017–26 | p (2017–) |
|---|---|---|---|---|---|---|---|---|---|---|
| spike | 100 | 20 d | 31 | +1.2% | 74% | +1.0% | 0.83 | +2.6% (13) | +0.2% (18) | 0.61 |
| spike | 120 | 20 d | 22 | +1.3% | 68% | +1.0% | 0.81 | +3.1% (4) | +0.9% (18) | 0.99 |
| spike | 120 | 60 d | 15 | +6.5% | 80% | +3.0% | 0.12 | +8.9% (4) | +5.7% (11) | 0.19 |
| turn | 100 | 20 d | 50 | +1.4% | 66% | +1.0% | 0.57 | −0.3% (22) | **+2.8% (28)** | **0.04** |
| turn | 120 | 20 d | 27 | +1.6% | 67% | +1.0% | 0.54 | −1.1% (8) | +2.7% (19) | 0.10 |
| turn | 100 | 60 d | 25 | +3.8% | 64% | +2.9% | 0.58 | +3.4% (12) | +4.2% (13) | 0.41 |
| turn | 120 | 60 d | 16 | +4.5% | 62% | +2.8% | 0.44 | +4.5% (5) | +4.4% (11) | 0.40 |

The 5-day tests (not shown) are all flat (p 0.11–0.71). Holm-adjusted p is 1.0 for every Nifty test.

**Sensex 2002–2026** (adds 2002–2007): same picture. The only raw p < 0.01 goes *against* the claim: in the 5 days after a turn from above 120, the Sensex averaged −0.9% vs +0.2% (p 0.006, Holm 0.07), all of it in 2002–2016 (−2.1%). Turn-from-100 over 20 days: −0.6% in 2002–2016, +2.7% in 2017– (p 0.055).

Turn-from-120 episodes (60-day spacing): Oct 2008, Feb 2009, Jun 2009, Oct 2009, Dec 2010, Mar 2020, then nine in 2022–2024 while MOVE stayed high, and Apr 2025. Nov 2026 isn't in the list because MOVE peaked at 106, below 120.

## Caveats

1. **Overlap between events and eras.** In 2022–2024 MOVE stayed above 100 for two years, so the "turn" fired again and again during a strong Nifty rally. The recent-era result leans on that one regime.
2. **Yahoo's Nifty starts Sep 2007.** The Sensex run adds five years; the NSE 1990 file wouldn't help, since MOVE starts in Nov 2002.
3. **Only his MOVE rule was tested.** His other signals (Fed first cut → Nifty top in 4–5 months, yield-curve inversion, credit spreads, reverse repo) are listed below.
4. A product built on this signal (AlphaSIP®) reports backtested and live returns; those weren't checked here.

## His other signals

| Signal | Status |
|---|---|
| Yield-curve inversion (10y − 3m) → recession | Tested in area 4: the most reliable recession warning on the site. Its effect on Nifty returns isn't tested yet |
| Fed funds peak → stay long; Nifty tops 4–5 months after the first cut | Only ~6 first cuts since 1990 (1995, 1998, 2001, 2007, 2019, 2024). Sep 2024 → Nifty top within the month fits; Jan 2001 doesn't (the Nifty was already falling). Too few to test |
| Nifty P/E bands for monthly allocation (> 28 out, < 15 fully in) | Valuation works ([NIFTY_FINDINGS.md](NIFTY_FINDINGS.md)), but P/B and dividend yield beat P/E, and P/E was rebased lower in Apr 2021, so fixed P/E thresholds from before 2021 no longer mean the same |
| High-yield / CCC credit spreads widening → crash | Not tested. FRED is blocked here; the HYG ÷ IEF ETF ratio (Yahoo, 2007–) is a usable stand-in |
| Fed reverse repo balance as "fuel" | Can't be tested: it only mattered in 2021–2024 |
