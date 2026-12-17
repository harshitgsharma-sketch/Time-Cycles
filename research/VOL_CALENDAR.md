# When does volatility arrive? A calendar of scheduled storms

*Run 14 Dec 2026. Pre-registered as #5 in [PREREGISTRATION.md](PREREGISTRATION.md) (H5.1–H5.4; one deviation, weekday matching, explained there). Code: [`vol_calendar.py`](vol_calendar.py); event dates: [`events/`](events/) (FOMC from federalreserve.gov, US CPI from bls.gov, RBI policy days from rbi.org.in, all read 14 Dec 2026); raw numbers: [`out/vol_calendar.json`](out/vol_calendar.json).*

## Method

The repo's main finding is that the Nifty's real rhythm is **clustered volatility**: storms bunch together. This study asks a different question: beyond that clustering, do *scheduled* events bring extra movement?

- **Baseline:** each day's expected variance comes from a GARCH(1,1) model with fat tails, refit every January on earlier data only (no hindsight).
- **Measure:** a day's surprise is z² = actual squared move ÷ expected variance. It averages 1, and is also scaled by its weekday's typical level, because Mondays carry the weekend.
- **Test:** an event "brings volatility" if its z² beats random days of the same year and weekday.

## Sensex, 2001–2026 (primary)

| Event | Days | Extra variance (95% CI) | p (Holm) | Both halves | Verdict |
|---|---|---|---|---|---|
| **Union Budget** | 31 | **×3.06** (1.69–4.58) | 0.010 | 3.9 / 2.2 | **Holds up** |
| **RBI policy day** | 137 | ×1.27 (0.99–1.59) | 0.012 | 1.6 / 1.0 | **Holds up**, but almost all of it before 2014 |
| **FOMC (next Indian day)** | 215 | ×1.27 (1.00–1.60) | 0.046 | 1.4 / 1.2 | **Holds up** |
| Election results | 5 | ×15.4 | 0.021 | — | Partly (5 days; 2009 +16%, 2004 −12%, 2024 −6%) |
| US CPI (next Indian day) | 310 | ×1.35 (0.99–1.79) | 0.73 | 1.7 / 1.0 | Not proven: mattered in 2001–13, not since |
| US option expiry (Indian Monday) | 311 | ×1.26 (0.91–1.74) | 0.73 | 1.1 / 1.4 | Not proven (it was ×1.51 before weekday matching: a Monday effect) |
| NSE monthly expiry day | 312 | ×0.97 (0.80–1.16) | 0.73 | 0.8 / 1.2 | **Ruled out**: no extra 25% variance |

On the Nifty (2011–) the same picture, with less data: FOMC ×1.16 (Holm 0.036), Budget ×2.4 (p 0.054), and expiry day ×1.12 (not significant).

## Other pre-registered tests

| Hypothesis | Result | Verdict |
|---|---|---|
| H5.2 India VIX rises before the event and falls after (the "vol crush") | **Budget: VIX −12.7% across the day, falling in 20 of 22 Budgets** (p 0.0002); up 3.7% in the 5 days before (p 0.056). **Elections: −22.9%** (p 0.0002). RBI: −1.5% (p 0.012) | **Holds up** for the fall after Budgets and elections; the rise before is weak |
| H5.3 Adding the event calendar improves out-of-sample volatility forecasts (2012–) | QLIKE loss −0.07% (Sensex), −0.37% (Nifty); Diebold–Mariano p 0.56 / 0.95 | **No**: too few event days, and the RBI/US multipliers add noise that cancels the Budget gain |
| H5.4 Event days hold more than their share of the biggest moves (top 5%) | 19% of days, 23% of the biggest days (Sensex, p 0.010); 20% vs 28% (Nifty, p 0.004) | **Holds up** |

## What this means

- **Indian volatility has a short, known calendar.**
  - Budget day is about three times as volatile as an ordinary day.
  - The election-result day is in a class of its own.
  - The Fed's decision lands on India the next morning with about a quarter more movement than usual.
  - RBI days used to matter, but mostly before inflation targeting (2016) made the RBI predictable.
- **Monthly F&O expiry is not a volatility event** for the index, despite its reputation. This confirms the price-side finding in [EXPIRY_EXPERIMENT.md](EXPIRY_EXPERIMENT.md): expiry matters for *direction* the next day, not for the size of moves on the day.
- **Options price these events correctly.** VIX falls right after Budgets and elections, as the uncertainty resolves. Buying protection just before a Budget has historically meant paying for volatility that drains away the next day.
- **The calendar is real but doesn't beat GARCH overall.** It matters on a handful of days a year, and those days are swamped by the clustering GARCH already captures. Use it as a list of known storms, not as a better model.

## The storm calendar (next six months, from the dates published so far)

Multipliers are learned from history and shrunk toward 1:
- Budget **2.4×**: 1 Feb 2027 (expected);
- FOMC next day **1.1×**: 28 Jan and 18 Mar 2027;
- RBI policy **1.1×**: the 2027 dates once RBI publishes the schedule;
- US expiry Monday **1.1×**;
- NSE expiry **0.85×**.

The page in the dashboard lists each date.
