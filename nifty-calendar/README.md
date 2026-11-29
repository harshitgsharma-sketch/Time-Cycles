# Nifty Calendar Cycles

A standalone dashboard of weekly, monthly, quarterly and yearly patterns in the Nifty 50. It is separate from the Time Cycles site in `dashboard/`.

```bash
.venv/bin/python research/nifty_calendar.py            # tests -> research/out/calendar.json (~40 s)
.venv/bin/python research/build_calendar_dashboard.py  # -> nifty-calendar/data.js
python3 -m http.server 8790 --directory nifty-calendar # open http://localhost:8790
```

**Data:** NSE daily closes (`data/nse/nifty50_close_daily.csv`, see `research/README.md`).

**Tests:** each pattern is compared with the data cut into 20-day blocks and reshuffled, so calm and stormy spells survive but their alignment with the calendar is broken. Then:
- Holm correction within each time scale.
- A check that the pattern shows up in both 1990–2007 and 2008–2026.

## What holds up (data to 27 Nov 2026)

| Scale | Holds up | One era only | No pattern |
|---|---|---|---|
| Week | Mondays move ~16% more (weekend news) | Weak Mondays / strong Wednesdays (1990–2007) | Weekly expiry day |
| Month | Turn of the month: last day + first 3 | – | Expiry day and week, day after expiry once turn-of-month days are removed, first vs second half |
| Quarter | – | – | Quarter-end (a weak hint only), results season, quarter start, month in quarter |
| Year | – | Budget-week volatility (before 2008) | Month of year, Sell in May, April, December, January barometer, election cycle, decade years |

Research tool, not trading advice.
