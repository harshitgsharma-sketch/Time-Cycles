# Seasons and Turns

A standalone dashboard for the Nifty 50 and five stocks (Castrol, Gulf Oil, Symphony, Amara Raja, DCB Bank). It shows:
- the best and worst months, weeks of the year, quarters and years
- whether the same ones lead in both halves of the history
- whether lows and highs keep arriving at the same point in the calendar

```bash
.venv/bin/python research/seasons_turns.py            # -> research/out/seasons_turns.json (~1 min)
.venv/bin/python research/march_oos.py                # fresh-stock check of the March pattern (downloads 20 stocks once)
.venv/bin/python research/expiry_window.py            # expiry-to-month-start window, Nifty and Sensex
.venv/bin/python research/build_seasons_dashboard.py  # -> seasons-turns/data.js
python3 -m http.server 8794 --directory seasons-turns
```

## Findings (data to 27 Nov 2026; expiry window to 4 Dec 2026)

- **The expiry-to-month-start window: the strongest calendar effect found.**
  - The window runs from the day after the monthly F&O expiry (last Thursday until Aug 2025, last Tuesday since) to the 3rd trading day of the next month. That's about 23% of trading days.
  - It carried 88% of the Nifty's gains since 2007 and 86% of the Sensex's since 2000.
  - It's weaker since 2016 (61–65% of gains), but it has kept working since the switch to Tuesday expiry.
  - The same window slid anywhere else in the month never comes close.
  - Code: `research/expiry_window.py`; background: `research/FLOW_CYCLES.md`.

- **March low, April rebound: real but episodic.**
  - Found in the Nifty and 4 of the 5 stocks: yearly and swing lows bunch in March, and April is strong.
  - It shows up again in 19 stocks chosen in advance (April beat March by 4.9 points, p = 0.014).
  - But a few sell-offs that bottomed in March carry it (2008–09, 2020, 2024, 2026). Without 2008 and 2020 it fades (p = 0.21), and the median year shows nothing.
  - It's stronger in smaller stocks, which fits India's fiscal year-end (advance tax, tax-loss selling) making March a common end-point for corrections.
- **Stock-specific calendars that pass:**
  - Amara Raja: month order repeats across both halves (weak Feb–Mar, strong April).
  - DCB Bank: 10% swing lows cluster in March.
  - Gulf Oil: the same calendar weeks lead in both halves.
  - Castrol: yearly lows in March, mainly since 2017 (one era only).
- **Nifty: no reliable best month, week, quarter or turning point.** Its best months (Dec, Jul, Feb) and worst (Oct, Mar, May) don't repeat across eras.

## Method

Turn timing is compared with 500 random price paths built from each asset's own daily moves, because drift alone pushes yearly lows early and highs late. Results are Holm-corrected within each asset and checked in both halves of the history.

Research tool, not trading advice.
