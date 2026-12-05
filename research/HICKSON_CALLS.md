# Scoring a Hurst-cycles forecaster: David Hickson (@SentientTrader)

*Run 5 Dec 2026. Calls: [`creator_calls/david_hickson_calls.csv`](creator_calls/david_hickson_calls.csv). Code: [`creator_calls.py`](creator_calls.py). Raw numbers: [`out/david_hickson_calls_scored.json`](out/david_hickson_calls_scored.json). Prices: Yahoo daily closes for ^GSPC. Background: [CREATOR_CYCLES.md](CREATOR_CYCLES.md).*

David Hickson is the most rigorous public practitioner of J.M. Hurst's cycle method. He publishes a dated S&P 500 update every two weeks, with nested cycle troughs, FLD crossings and price targets. This page asks: **when his cycle analysis pointed one way, did the S&P 500 go that way?**

## The short version

| Horizon | Calls | His hit rate | Always long, same dates | p vs coin | p vs shuffled calls | Following him (avg per call) | Always long |
|---|---|---|---|---|---|---|---|
| 10 trading days | 143 | 52% | 57% | 0.31 | 0.25 | +0.02% | +0.33% |
| **21 trading days** | 142 | **54%** | **61%** | 0.18 | **0.09** | +0.42% | +0.90% |
| 63 trading days | 139 | 50% | 73% | 0.57 | 0.29 | −0.33% | +3.15% |
| His own stated horizon | 142 | 53% | 63% | 0.28 | 0.16 | +0.09% | +1.18% |

**Bottom line:** Hurst cycles as Hickson practises them hold a **weak hint of timing information but no usable edge**. Following his calls made less than half of what staying long did at every horizon. Over 3 months he was right exactly half the time, against 73% for always long.

- **Bull calls work, bear calls don't.** After his 60 bull calls the S&P rose 68% of the time over the next month (+1.6% on average), against 61% for any date. After his 82 bear calls it *rose* 56% of the time (+0.4%). Over 3 months it rose about 3.1–3.3% after both. His bear calls mark slightly weaker months, not falling ones.
- **That gap is the "hint".** Shuffling his bull/bear labels across the same dates beats his 21-day hit rate only 9% of the time. That's suggestive, not significant, and it's one of four horizons tried.
- **The problem is the method's built-in bias.** 57% of his calls were bearish in a market that rose most of the time. Hurst's model always has a trough "ahead", so it spends much of each cycle pointing down.
- **Stated price targets: 2 of 5 reached.** S&P above 3,075 by Nov 2019 (reached 3,122) and above 5,610 by Sep 2024 (reached 5,648). Missed: 6,780 by Aug 2025 (high 6,469), 4,660 in the April 2025 crash (low 4,983) and 3,580 in Jan 2023 (low 3,899).
- **No improvement over time:** 55% right at 21 days in 2018–2022, 52% in 2023–2026. High-confidence calls were no better than medium (54% vs 53%).

## How calls were coded

- **Source:** all 270 channel videos were listed; 209 S&P "Market Update" videos (Sep 2018 – Nov 2026) were read through YouTube's transcript panel, from the S&P section of each video. Gold, Bitcoin, currency and teaching-only videos were left out. All videos are public; none were members-only.
- **Rule:** the call is the direction he expected for the S&P over roughly the next month. "A trough is forming/has formed, expect a bounce" = bull. "Expect a move down into the next trough", an F-category short, or "turning bearish" = bear. When he presented two alternatives without a lean, or the move was "up, then down" within the month, the video was coded **neutral and excluded** (59 videos, 28%). That leaves 144 scored calls. The default horizon is 21 trading days; 42 or 63 days where he pointed to a trough months away.
- **Entry:** the last close on or before the publish date.
- **Fair null:** his bull/bear labels shuffled across the same dates 20,000 times. This keeps his bearish tilt and the market's path, so it isolates timing.

## Caveats

1. **I coded the calls** from transcript extracts (the S&P part of each video, filtered for direction words), not full viewing. Hurst updates are full of conditionals ("if price crosses the FLD…"), so coding is a judgement call. Each CSV row has the words it rests on and can be corrected.
2. **Neutral exclusions could flatter or hurt him.** A stricter coder would drop more; a looser one would force calls on the ambiguous 59.
3. **Overlap:** fortnightly calls share most of their 63-day windows, so 63-day results are close to one long-run bet. This makes the p-values too generous, which strengthens the "no edge" result.
4. **He doesn't claim to be a directional forecaster.** He frames the analysis as "anticipation, not prediction" and trades the FLD interactions as they confirm. A trade-level test (entering on confirmed FLD crosses with his targets and stops) would test that claim more fairly. It needs the FLD rules coded, not his commentary.
5. Results are for the S&P 500 only. One Nifty video (Nov 2021) exists, which isn't enough to score.

## What this means for the repo

- It agrees with area 5: Hurst's nominal cycles don't stand out from noise in the spectrum, and in practice their directional value is small.
- The only usable part is asymmetric. His "trough has formed, expect a bounce" calls did better than chance, in line with the repo's finding that buying weakness in a rising market pays. "Trough ahead" bear calls were wrong more often than right.
- The next test, if any: **code the FLD rules** (price crossing a cycle's FLD after a confirmed trough, with the projected target) and backtest them mechanically on the S&P and Nifty against random entry dates.
