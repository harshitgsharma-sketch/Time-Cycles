# The life cycle of effects: what fades, what doesn't, and when

*Run 14 Dec 2026. Pre-registered as #3 in [PREREGISTRATION.md](PREREGISTRATION.md) (H3.1–H3.5). Code: [`effect_lifecycle.py`](effect_lifecycle.py); raw numbers, including every effect year by year: [`out/effect_lifecycle.json`](out/effect_lifecycle.json). Data: Sensex daily with opens, Jul 1997 – 11 Dec 2026; S&P 500; NSE participant open interest 2012–2026.*

## The short version

| Hypothesis | Result | Verdict |
|---|---|---|
| H3.1 Indian anomalies shrink over time (10 effects pooled, each standardised and pointed the way it worked in 1998–2011) | **−0.22 standard deviations per decade**, 95% CI −0.37 to −0.07, p 0.002. Dropping any one effect leaves −0.18 to −0.24 | **Holds up** |
| H3.2 Day-to-day autocorrelation falls toward zero (more efficient market) | 0.065 (1998–2011) → 0.029 (2012–), slope −0.003 a year, p 0.036 one-sided | **Holds up** (small) |
| H3.3 The S&P's lead on the Nifty's *intraday* (open-to-close) move is near zero | Average +0.008 across 29 years (the overnight gap carries +0.27); single years swing from −0.37 to +0.61 | **No** as pre-registered (±0.02 every year was too tight for yearly noise). In substance there's no exploitable lead: the gap absorbs it |
| H3.4 Effects break at known structural events (SIP boom, weekly options, retail F&O surge, SEBI curbs) | 0 of 7 breaks fall within 6 months of an event; none of the breaks is significant on its own | **No** |
| H3.5 More derivatives open interest → smaller expiry effect | **The opposite:** +39 bp per unit of log OI, p 0.017 (with trend control; exploratory) | Reversed |

## What fades and how fast

Each effect is shown 1998–2011 vs 2012–2026; the half-life is a rough exponential fit and is only reported:

| Effect | 1998–2011 | 2012–2026 | Trend (pointed the original way) | Half-life |
|---|---|---|---|---|
| Turn of month (bp/day, vs other days) | +28.5 | +6.0 | −1.08 bp a year (p 0.012) | ~12 years |
| Day after monthly expiry | +32.4 | +16.4 | −0.56 a year (p 0.68) | ~34 years (fit is flat) |
| Monday | +7.6 | −8.8 | sign flipped | <1 year |
| Wednesday | +9.6 | +3.0 | flat | — |
| Time-series momentum (12-1 month) | +79 | +29 | −3.9 a year (p 0.27) | ~15 years |
| Lag-1 autocorrelation | 0.065 | 0.029 | −0.003 a year (p 0.07) | ~16 years |
| S&P lead, close-to-close | 0.31 | 0.25 | flat | doesn't fade (it's time-zone arithmetic, not an inefficiency) |
| Pre-Budget run-up (5 days before) | −30 | −22 | noisy | — |

- **The turn of the month is the clearest decline.** Its strongest break is May 2012 (+29 bp before, +5 after), but even that break is weak (p 0.15) and isn't near any listed event. It looks like a slow erosion rather than a switch flipped by one event.
- **The day after expiry fades much less.** Its yearly values are noisy, but it is about +16 bp in the second half, and its monthly change-point search finds no break (p 0.93). Together with [EXPIRY_EXPERIMENT.md](EXPIRY_EXPERIMENT.md), this is why the expiry day, not the turn of month, is the candidate that remains.
- **The S&P "lead" isn't an inefficiency.** It's simply that the US closes after India. India's overnight gap absorbs it (0.27), and the intraday part averages zero. It doesn't fade because there's nothing to arbitrage.

## Open interest and the expiry effect (exploratory)

I predicted that a bigger derivatives market would arbitrage the expiry effect away. The data say the reverse: months with more index futures and options open interest had a *larger* day-after-expiry effect (p 0.017, with a time trend). That fits the effect being *caused* by derivatives (the roll and re-hedging after expiry) rather than being an arbitrage opportunity. Two cautions:
- open interest is counted in contracts, and lot sizes changed (largest change: Nov 2024);
- this was one of several exploratory looks.

## Bottom line

Across ten effects, Indian anomalies shrink by about a fifth of a standard deviation per decade. The market is slowly getting more efficient, which matches the US evidence after publication. The decline is gradual, not tied to SIP or SEBI milestones. The one calendar effect that *doesn't* fade is also the one with a derivatives mechanism.
