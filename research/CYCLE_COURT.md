# Cycle Court: put any timing claim on trial

*Run 17 Dec 2026. Pre-registered as #10 in [PREREGISTRATION.md](PREREGISTRATION.md) (H10.1–H10.3). Code: [`cycle_court.py`](cycle_court.py); raw numbers: [`out/cycle_court.json`](out/cycle_court.json). Try it in the browser: `dashboard/court.html`.*

## What it does

Describe a claim as a condition on the day ("Mercury is retrograde", "trading day 1–3 of the month", "5 days before the Budget"), and the court compares the Sensex's return on those days with all other days since July 1997 (about 7,200 trading days).

- **Null:** the claim's own day pattern is slid along the market's history to 2,000 random offsets. The pattern keeps its shape and clustering, and the market keeps its volatility; only the link between the two is broken.
- **Both halves** of the history must agree on the sign.
- **How big could it hide?** A "no" isn't proof of nothing. The court reports the largest effect the data still allows (95%).

## Does the court itself work?

| Check | Target | Result | |
|---|---|---|---|
| **H10.1** Empty claims that "hold up": 500 random day sets + 500 random planet-like spans | ≤ 5%, upper limit ≤ 6.5% | 3.6% and 5.2%; **4.4% together** (upper limit 5.9%) | Pass, see note |
| **H10.2** Finds a planted +10 bp/day on 25% of days | ≥ 80% | **86%** scattered days, **82%** long spans | Pass |
| **H10.3** Reproduces four known results | All four | Turn of month passes, full Moon and Mercury retrograde fail. **Diwali doesn't fail as expected** | **Not passed** |

**Note on H10.1.** The first run used random *day-of-month* rules instead of random days. Those held up 9.8% of the time, and the check failed (6.8% overall). To find out why, the same kind of rule was rerun with the market shifted by a year or more, so no calendar effect can remain: the rate fell to 3.4%. So the engine isn't too lenient; the Sensex does have day-of-month effects that random calendar rules run into. The turn of the month is only part of that (it makes up 22% of the days in rules that held up, and 19% in the rest). The lesson carries over to anyone testing calendar rules: **about one random date rule in ten will look good on the Sensex.**

**Note on H10.3.** The Diwali window (2 trading days before to 5 after) earns +16.5 bp/day over other days, p 0.046 on its own and 0.14 after correcting for the four claims. The repo's earlier test used ±5 days and got nothing (adjusted p 1.0). A window that works at one width and not another is weak evidence. It goes into the [forward ledger](LEDGER.md) rather than into the findings.

## Re-trial of the repo's earlier verdicts

22 claims, with Holm correction across all of them. Effects are bp/day against other days.

| Claim | Effect | p | Holm | Largest effect still possible, either way | Verdict |
|---|---|---|---|---|---|
| Day after monthly expiry | **+24.0** | 0.0015 | 0.03 | 40 | **Holds up** (found by exploring, so it needs the ledger) |
| Day after a Fed decision | +20.0 | 0.027 | 0.57 | 37 | Partly |
| Wednesday strength | +6.4 | 0.06 | 1.0 | 15 | Not proven |
| December strength | +8.6 | 0.08 | 1.0 | 22 | Not proven |
| Monday weakness | −0.1 | 0.54 | 1.0 | 9 | Not proven |
| Sell in May | −0.6 | 0.45 | 1.0 | 8 | Not proven |
| September weakness | −0.7 | 0.41 | 1.0 | 14 | Not proven |
| Saturn in Pisces or Aries is bad | −3.4 | 0.16 | 1.0 | 12 | Not proven |
| Eclipse days are weak | +0.4 | 0.49 | 1.0 | 25 | Not proven (rerun 26 Dec 2026 with penumbral lunar eclipses added: 132 days, was 103 at −9.3, p 0.22) |
| Moon in Rohini is good | +5.5 | 0.26 | 1.0 | 22 | Not proven |
| Jupiter, Mars, Venus retrograde are weak | +0.3, +3.4, +3.8 | 0.56–0.72 | 1.0 | 6, 16, 18 | Not proven |

Four more claims can be turned away in the direction they were made. At 95%, the data leaves less than 5 bp/day for them:

| Claim | Effect | Most the claim could still be worth |
|---|---|---|
| Jupiter in Sagittarius, Pisces or Cancer is bullish | −9.1 | −0.8 |
| The 5 days before the Budget are strong | −25.4 | −1.2 |
| Saturn retrograde is weak | +3.8 (the wrong way) | 1.6 |
| The waxing Moon is bullish | −2.8 | 4.2 |

This one-sided reading was added after the run, so it is exploratory.

## What this changes

- **No earlier "No" is *ruled out* by the pre-registered two-sided test.** 29 years of daily data can't exclude effects of 5 bp/day (about 13% a year if it applied every day) for most claims. The honest wording for most of the repo's "No" results is "no evidence, and any effect is smaller than X".
- **Rare events are the least settled.** Eclipse days could still hide ±25 bp (±37 before penumbral eclipses were added).
- **One claim was strengthened:** the day after expiry survives correction across all 22 claims.

## Limits

- One market and one era. The court has no out-of-sample test unless you give it the date the claim was made.
- It counts only the claims in each batch, not all the claims you tried before. Trying 20 conditions in the browser and keeping the best is the mistake shown in [FAKE_GURUS.md](FAKE_GURUS.md).

**Era check on the day after expiry (added 17 Dec 2026).** The effect is positive in both halves but not steady: +22 bp in 2000–04, +59 in 2005–09, +14 in 2010–14, +24 in 2015–19, **0 in 2020–24** (−72 and −76 in 2020 and 2021) and +26 since 2025. "Holds up" here means it passed the test's rules, not that it works every year.
