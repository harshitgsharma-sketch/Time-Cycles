# Scoring a YouTube forecaster's calls: Sharad Jhunjhunwala (@sharadjhun)

*Run 5 Dec 2026. Calls: [`creator_calls/sharad_jhunjhunwala_calls.csv`](creator_calls/sharad_jhunjhunwala_calls.csv). Code: [`creator_calls.py`](creator_calls.py). Raw numbers: [`out/sharad_jhunjhunwala_calls_scored.json`](out/sharad_jhunjhunwala_calls_scored.json). Prices: Yahoo daily closes for ^NSEI and ^NSEBANK.*

The channel teaches W.D. Gann time cycles, "footprint matching" against history, Saros and Shemitah, and Hindu-calendar timing. [NIFTY_FINDINGS.md](NIFTY_FINDINGS.md) already tested those *methods* on 36 years of Nifty data and found nothing. This page tests the *forecaster*: when he took a side in public, was the market's next move his way?

## The short version

| Horizon | Calls | His hit rate | Always long, same dates | p vs coin | p vs shuffled calls | Following him (avg per call) | Always long |
|---|---|---|---|---|---|---|---|
| 10 trading days | 27 | **63%** | 56% | 0.12 | 0.14 | +0.64% | +0.61% |
| 1 month (21 days) | 27 | 41% | 56% | 0.88 | 0.90 | −0.31% | +1.85% |
| 3 months (63 days) | 26 | 42% | **73%** | 0.84 | 0.77 | **−2.00%** | **+4.68%** |
| His own stated horizon | 27 | 44% | 74% | 0.78 | 0.72 | −1.12% | +4.04% |

**Bottom line:** no measurable skill. Over 1–3 months his calls did worse than a coin and much worse than staying long. Taking his side every time lost about 2% per call over 3 months, while staying long made about 4.7%. The only hint of an edge is at 10 days (63%), which isn't significant with 27 calls and disappears by one month.

- **Bear calls carry the losses.** 16 of 27 calls were bearish; at 3 months only 4 of 16 were right, and the Nifty *rose* 5.4% on average after them. Bull calls were 7 of 10 right at 3 months, about what always-long gives (73%).
- **Stated targets: 0 of 3 reached.** "Correction of 6–8%" (Jun 2021): the biggest fall was 1.4%. "16k, 15k or 14k is a matter of 1 day" (Aug 2022): the low was 16,818. "4-digit BankNifty" (Dec 2022, repeated through Sep 2023): the low was 39,052. One stop-loss short (Jul 2021, stop 15,962) wasn't stopped out within 10 days, but it made only 0.2%.
- **Confidence doesn't help.** The calls stated most clearly (high confidence) were right 8 of 17 times at 3 months; medium ones 3 of 9.

## How calls were chosen

- **Source:** all 258 videos (Dec 2020–Nov 2026) were listed with publish dates. 81 are members-only and couldn't be read, so this tests his **public** calls only. His members outlooks may be better or worse.
- **What counts as a call:** a public video whose title or transcript takes a clear side on the Nifty or BankNifty. Titles posed as questions ("15000 or 19000?", "14600 or 19000 on Nifty is on You to Decide") and philosophy videos were left out. 27 calls survived. Each row in the CSV has the words it rests on.
- **Entry:** the last close on or before the publish date.
- **Fair null:** besides the 50% coin and always-long, his bull/bear labels were shuffled across the same dates 20,000 times. This keeps his bias (16 bear, 11 bull) and the market's path, and asks whether the *timing* of his views added anything. It didn't (p 0.14–0.90).

## Caveats

1. **I coded the calls.** Auto-translated Hindi transcripts are rough; "high" vs "medium" marks how explicit the call was. The CSV is there to be checked and corrected.
2. **Overlap:** calls a few weeks apart share part of their 3-month windows, so they aren't fully independent. That makes the p-values *too generous*, which strengthens the "no skill" result.
3. **Missing channels:** he says many calls went out on Telegram and Twitter in real time (e.g. "buy at 16800 and sell at 17800"). Those aren't here.
4. **His "inversion" defence:** he says a time-cycle date can mark a top or a bottom. Direction scoring can't capture that; a test on move *size* around his dates would (see the next steps below).
5. **Last call (25 Oct 2026)** has 1 month of data only.

## Next steps

- **Move-size test of his published Gann dates** (direction-agnostic): is the market's absolute move larger around them than on random dates? This needs his date lists (members videos or Telegram).
- **Footprint analogs**: test his core method directly. Find the past windows most like today and check whether what followed them predicts the next 20–60 days, with a block-bootstrap null.
- The scorer is generic. Any commentator's calls can be scored by adding a CSV in `research/creator_calls/`.
