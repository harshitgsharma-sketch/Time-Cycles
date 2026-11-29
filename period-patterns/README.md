# Period Patterns

A standalone dashboard that treats each week, month, quarter and year as one bar and looks for patterns from one bar to the next. It covers the Nifty 50 and five stocks: Castrol, Gulf Oil, Symphony, Amara Raja and DCB Bank. Results that don't pass are hidden behind a toggle.

```bash
.venv/bin/python research/period_patterns.py          # -> research/out/period_patterns.json (~20 s)
.venv/bin/python research/build_period_dashboard.py   # -> period-patterns/data.js
python3 -m http.server 8792 --directory period-patterns
```

A period's return is its closing price vs the previous period's close. The period's opening price is, in effect, that previous close. Unfinished first and last periods are dropped.

## What is tested for each asset and period

- follow-through
- after up vs down
- streaks
- after the biggest moves
- trend over the last quarter or year
- variance ratio (do moves build up or cancel?)
- runs test (streaky or choppy?)
- position in the year
- barometer: first part of a period → the rest

Every test has a fair null, is Holm-corrected within each asset and period, and is checked in both halves of the history.

## Findings (data to 27 Nov 2026)

- **The broad pattern is drift, not a cycle.** The longer the period, the more often it ends up. For the Nifty that's 55% of weeks, 57% of months, 61% of quarters and 76% of years. For single stocks the drift is small next to their swings, so they stay closer to 50%.
- **Only 2 of 293 tests pass correction, and both hold in one half only:**
  - Nifty weeks were streakier than coin flips in 1990–2007, but not since 2008.
  - Symphony's week of the month matters in 2019–2026 only.
- **Recurring near miss:** the week containing the turn of the month is the best week for the Nifty, Castrol and Symphony. This is the daily turn-of-month effect seen at the weekly scale.
- **Yearly tests rarely pass:** they have only 10–35 periods.

Research tool, not trading advice.
