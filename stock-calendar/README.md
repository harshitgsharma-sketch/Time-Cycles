# Stock Calendar Cycles

A standalone dashboard of weekly, monthly, quarterly and yearly patterns in five NSE stocks, with the Nifty 50 as the benchmark. It is separate from the Time Cycles site (`dashboard/`) and the Nifty calendar dashboard (`nifty-calendar/`).

```bash
.venv/bin/python research/fetch_stocks.py            # Yahoo Finance daily data -> data/stocks/
.venv/bin/python research/stock_calendar.py          # tests -> research/out/stocks_calendar.json (~3 min)
.venv/bin/python research/build_stock_dashboard.py   # -> stock-calendar/data.js
python3 -m http.server 8791 --directory stock-calendar
```

The Nifty column needs `research/out/calendar.json`, so run `research/nifty_calendar.py` first. To add a stock, add it to `STOCKS` in `research/fetch_stocks.py` (and a sector in `research/stock_calendar.py`), then rerun all three steps.

## Data

Yahoo Finance closes, adjusted for splits and bonuses but not dividends.

| Stock | Ticker | From | Notes |
|---|---|---|---|
| Castrol India | CASTROLIND.NS | Aug 2007 | Yahoo repeats one stale price with zero volume from Mar 2003 to Aug 2007, so earlier data is unusable |
| Gulf Oil Lubricants | GULFOILLUB.NS | Jul 2014 | Listing after the demerger |
| Symphony | SYMPHONY.NS | Jun 2011 | Yahoo's earliest data |
| Amara Raja Energy & Mobility | ARE&M.NS | Jul 2002 | Yahoo misdates the 2006 5:1 split; the two affected days are dropped |
| DCB Bank | DCBBANK.NS | Oct 2006 | Listing |

Zero-volume days are stale quotes and are dropped, together with the next day.

## Findings (data to 27 Nov 2026)

| Stock | Holds up (both halves of its history) | Belongs to the stock? |
|---|---|---|
| Castrol India | Nothing; Monday moves and the month profile appear only in 2017–2026 | – |
| Gulf Oil | Mondays move ~18% more | Weekend news, as for the market |
| Symphony | Nothing | – |
| Amara Raja | Mondays move ~17% more; April strong; quarter of the year differs | April: yes (holds vs the Nifty) |
| DCB Bank | Week before monthly expiry weak (−74%/yr pace); April strong | Both: yes (hold vs the Nifty) |

**Caveat:** with five stocks and about 40 tests each, roughly one "Holds up" is expected by luck across the whole page. Patterns that are both stock-specific and present in both halves are the ones worth a fundamental explanation. Two candidates:
- April strength in Amara Raja and DCB Bank (fiscal-year flows, or Q4 results expectations?)
- DCB's pre-expiry weakness (F&O positioning?)

Research tool, not trading advice.
