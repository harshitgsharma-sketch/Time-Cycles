# Is the "expiry window" about expiry? A natural experiment

*Run 14 Dec 2026. Pre-registered as #2 in [PREREGISTRATION.md](PREREGISTRATION.md) (H2.1–H2.6). Code: [`expiry_experiment.py`](expiry_experiment.py); raw numbers: [`out/expiry_experiment.json`](out/expiry_experiment.json). Data: Sensex daily Jun 2000 – 11 Dec 2026 (319 months, the primary sample), Nifty 50 Sep 2007 – 11 Dec 2026 (232 months).*

## The question

The strongest timing effect in the repo is the window from the day after the monthly F&O expiry to the 3rd trading day of the next month. Its gains could come from **expiry** (options and futures rolling over) or from the **turn of the month** (salaries, SIPs, fund inflows). The two always overlap, so the original study couldn't tell them apart.

## The natural experiment

- **Spacing:** the last Thursday lands anywhere from the 25th to the 31st. Across 319 months, expiry was the last trading day 56 times, one day before it 127 times, and 2, 3 and 4 days before it 48, 55 and 33 times. That spacing has nothing to do with markets, so it separates the two effects.
- **The fair null:** reshuffle each month's expiry position across months. This keeps every month's returns and the turn of the month exactly as they were, and only breaks the link between returns and where expiry actually fell. It matters: because every late-month day is strong, a *fake* expiry window in the last week still averages about +9 bp a day.
- **The rule change:** on 1 Sep 2025, NSE moved the Nifty expiry from Thursday to Tuesday. If expiry drives the bump, the bump should move with it.

## Pre-registered results

Holm-corrected within the family; Sensex is the primary market.

| Hypothesis | Result | p (Holm) | Verdict |
|---|---|---|---|
| H2.1 Turn of month beats other days, controlling for expiry | +11.2 bp/day (Sensex), +6.5 (Nifty). **First half +23.8, second half −1.2** | 0.006 (0.028) | **Partly**: real over the whole sample, gone since 2013 |
| H2.2 Days +1..+3 after expiry beat other days, controlling for turn of month | +12.1 bp/day vs +9.0 for a random late-month position | 0.27 (1.0) | **Not proven**: not separable from "late in the month" over 3 days |
| H2.3 Days after expiry but before month-end beat the same days before expiry | Sensex +4.8 bp (p 0.30); Nifty +17.6 bp (p 0.043) | 0.30 (1.0) | No on the primary market |
| H2.4 Since Sep 2025 the bump follows the real Tuesday, not a phantom Thursday | Days +1..+2: **+25.5 bp after the real Tuesday, −28.3 bp after the phantom Thursday**; gap +53.8 bp | see note | **Direction confirmed, weakly**: a gap that large showed up in 5.6% (Sensex) and 4.5% (Nifty) of the 16-month windows before the switch |
| H2.5 The day after a *weekly* expiry beats other days | −0.9 bp (weekday and month fixed effects) | 0.55 (1.0) | **No** |
| H2.6 Expiry day itself has bigger moves than GARCH expects | Sensex 0.97×, Nifty 1.08× | 0.61 (1.0) | **No** |

Note on H2.4: a bootstrap over the 16 months gave p 0.006, but it ignores how noisy 16-month windows were before the switch. The empirical comparison (~5%) is the honest one.

## What the exploratory checks show

These were added after the confirmatory run, so they can't produce a "holds up" verdict.

Each day was given its own dummy, with month fixed effects (Sensex, bp/day, standard error in brackets):

| Day | 2000–2012 | 2013–2019 | 2020–2026 |
|---|---|---|---|
| **Day after expiry (+1)** | **+16 (17)** | **+17 (10)** | **+17 (15)** |
| Expiry +2 | −2 | +7 | +25 |
| Expiry +3 | −11 | −12 | +21 |
| Last day of month | +43 (16) | +8 | −17 |
| 1st day of month | +44 (16) | +7 | +3 |
| 2nd day of month | +37 (13) | −11 | +6 |

- **The classic turn-of-month effect faded.** It was about +40 bp a day in 2000–12 and is near zero since 2013. The US turn of month is also gone since 2007 (+1.6 bp, p 0.68).
- **The day after expiry did not fade.** It is +16 to +17 bp in all three eras on the Sensex, and +19 to +31 on the Nifty. Against reshuffled expiry positions, day +1 alone gives Nifty +22 bp vs a null of +3 (p 0.017; since 2013 p 0.044) and Sensex +15 vs +4 (p 0.08).
- **Weekly expiries leave no trace.** Only the monthly roll matters, which fits a mechanism tied to futures roll-over and fresh monthly positioning rather than option decay.
- **Before index F&O existed** (Jul 1997 – May 2000, 35 months), the Sensex's turn of month was +14 bp (standard error 20). That's too short to tell anything.

## Bottom line

The "expiry window" is two effects stacked:
1. a **turn-of-month effect** that was large until about 2012 and has since faded, like the US one;
2. a **day-after-monthly-expiry effect** of roughly +15–20 bp that has held its size for 26 years and, in its first 16 months, followed the expiry date when SEBI moved it.

The second is now most of what's left. It's suggestive, not settled: it's exploratory and p ≈ 0.02–0.08. That makes it the best candidate in the repo for the forward ledger (#1): every month from now on is a fresh, untouched test, with a clear prediction that **the day after the last-Tuesday expiry beats an average day**.
