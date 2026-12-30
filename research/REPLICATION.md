# Replication: do our claims show up in 15 more markets?

*Pre-registered as #11 in [PREREGISTRATION.md](PREREGISTRATION.md) (commit `6f568a8`, before `replication.py` existed). Run 29 Dec 2026 on Yahoo daily closes to 24–28 Dec 2026. Script: `research/replication.py`; numbers: `research/out/replication.json`.*

**In one line:** the broad calendar effects travel. The turn of the month, Halloween, quarter-end strength, a stronger dollar hurting stocks, and bigger moves after Fed decisions all show up across the 15 markets. Timing effects fade there too. India's expiry-specific findings and the US cycle and calendar curiosities don't travel.

## Markets

Brazil, Mexico, Indonesia, Korea, Taiwan, South Africa (from 2012), Malaysia, Turkey, Israel, Hong Kong, China (Shanghai), Japan, Singapore, Australia and Canada. Most series start in 1993–97. Eight have a monthly index-option expiry that the expiry tests can use: Brazil, Mexico, Korea, Taiwan, Hong Kong, Japan, Australia and Canada.

## Results

The verdict rule was fixed in advance:
- **Directional claims** need two things: a sign test across markets that passes Holm correction across the 12 claims, and a random-effects pooled estimate in the claimed direction.
- **Cycle and "some months" claims** need more markets to pass than the 5% expected by chance.

| # | Claim (site) | Verdict | Markets in the claimed direction | Pooled effect | Markets significant after Holm |
|---|---|---|---|---|---|
| R1 | Turn of the month | **Replicates** | 15 of 15 | +9.5 bp/day (se 1.4) | 9 of 15 |
| R2 | Day after monthly expiry | Does not replicate | 4 of 8 | −1.3 bp (se 2.4) | 0 of 8 |
| R3 | Expiry window (day after expiry → 3rd trading day) | **Replicates**, but see below | 8 of 8 | +5.2 bp/day (se 1.1) | 2 of 8 |
| R4 | Quarter-end dressing (last 5 days) | **Replicates** | 13 of 15 | +5.5 bp/day (se 1.2) | 2 of 15 |
| R5 | Halloween: Nov–Apr beats May–Oct | **Replicates** | 15 of 15 | +1.0% a month (se 0.15) | 1 of 15 |
| R6 | Some calendar months are reliably better | Does not replicate | 3 of 15 pass (claim p 0.18 after Holm) | n/a | 0 of 15 |
| R7 | Years ending in 7 are bear years | Does not replicate | 5 of 14 | +5.2% (wrong sign) | 0 of 14 |
| R8 | Hurst 20-week cycle | Does not replicate | 0 of 15 beat the strict bar | n/a | n/a |
| R9 | Hurst 54-month cycle | Does not replicate | 0 of 15 beat the strict bar | n/a | n/a |
| R10 | Timing effects fade (turn of the month) | **Replicates** | 14 of 15 shrinking | −0.66 bp/day per year (se 0.10) | 5 of 15 |
| R11 | The day after a Fed decision brings bigger moves | **Replicates** | 14 of 15 | +21% variance (se 5%) | 1 of 15 |
| R12 | A strong dollar hurts local stocks | **Replicates** | 13 of 15 | Fisher z −0.16 (se 0.05) | 0 of 15 |

How to read the last column: a claim can replicate while few single markets pass on their own. One market's 25–30 years is short for a few basis points a day. The pooled estimate across markets is what has the power.

### The expiry window is mostly the turn of the month

The expiry window (R3) spans the end of one month and the first trading days of the next, so it contains the turn-of-the-month days. The pre-registered test didn't control for that. An exploratory re-run with a turn-of-month control, not pre-registered and giving no verdict, finds:
- the window adds little on its own (Japan +6.7 and Australia +4.0 bp/day, one-sided p ≈ 0.04; the other six nothing);
- Hong Kong can't be separated: its expiry is the second-last business day, so the window *is* the turn of the month.

So India's "most gains come in the expiry window" finding (r-expiry) travels mainly as the turn-of-month effect. The extra lift from expiry itself is Indian, which fits R2: the day after expiry is not special elsewhere either.

## What this changes on the site

The India and US verdicts are unchanged, as pre-registered. Each re-run claim now carries an "Elsewhere: …" line in its evidence. Three claims gain support from elsewhere:
- **Halloween:** already global, now confirmed again with fresh data.
- **Quarter-end strength:** "mixed" in India, but it replicates across these markets.
- **The dollar effect:** "mixed" in India, but it replicates across these markets.

Three US curiosities lose support: the Hurst 20-week and 54-month cycles, and Gann's years ending in 7.

## Limits

- **Overlap with #7:** 13 of the 15 markets were already in the world-twins study (#7). So R1, R2 and R5 are largely re-runs of known results, not independent evidence. The fresh evidence is South Africa plus two more years of data.
- **Yahoo data:** index levels without dividends, and some long holiday stretches. Stale-price runs and moves of 25% or more were dropped, as in #7.
- **Fed timing:** "The first local session after the decision" was read as the first close after 2 pm New York. That's the same day for Brazil, Mexico and Canada, and the next day for the others. This is an interpretation of the registered wording, written into the code before the run.
- **Not re-run:** 17 claims rest on Indian events, Indian stock or positioning data, US-only history, or non-market data (see the pre-registration).

## Deviation

- **The pre-registration says R2 and R3 cover 9 markets with an expiry rule.** The listed rules give 8 (Brazil, Mexico, Korea, Taiwan, Hong Kong, Japan, Australia, Canada). This was a counting slip in the text; the market list and rules were followed as written.
