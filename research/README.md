# Research: Nifty deep dive

Findings: [NIFTY_FINDINGS.md](NIFTY_FINDINGS.md).

## Reproduce

```bash
.venv/bin/pip install -r requirements.txt          # includes ephem
.venv/bin/python research/ephemeris.py             # planet positions + events, 1990–2032 (~2 s)
.venv/bin/python research/nifty_deep.py            # all tests (~30 s) -> research/out/results.json
.venv/bin/python research/nifty_deep.py gann       # rerun one section, keep the rest
.venv/bin/python research/creator_calls.py research/creator_calls/sharad_jhunjhunwala_calls.csv   # score a YouTuber's calls ([CREATOR_CALLS.md](CREATOR_CALLS.md))
.venv/bin/python research/creator_calls.py research/creator_calls/david_hickson_calls.csv      # Hurst forecaster on the S&P 500 ([HICKSON_CALLS.md](HICKSON_CALLS.md))
.venv/bin/python research/creator_ideas.py         # RSI regimes, volatility squeeze, analogs, banks lead (~25 s) ([CREATOR_IDEAS.md](CREATOR_IDEAS.md))
.venv/bin/python research/creator_cycles.py        # oil 10-year lead, Armstrong ECM dates, midterm-year low (~30 s) ([CREATOR_CYCLES.md](CREATOR_CYCLES.md))
.venv/bin/python research/astro_claims.py          # Moon nakshatra, Bayer's Venus rule, dated astrology calls (~10 s) ([ASTRO_CREATORS.md](ASTRO_CREATORS.md))
.venv/bin/python research/astro_long.py            # 13 slow-planet rules on S&P 1871-, Sensex, Nifty; long dated calls (~20 s) ([ASTRO_LONG.md](ASTRO_LONG.md))
.venv/bin/python research/sector_deep.py          # all the above on Bank, IT, Energy, FMCG, Auto, absolute and vs Nifty (~5 min) ([SECTOR_FINDINGS.md](SECTOR_FINDINGS.md))
.venv/bin/python research/flows_calendar.py        # F&O expiry, quarter-end, advance tax, MSCI, Budget, SIP windows (~1 min) ([FLOW_CYCLES.md](FLOW_CYCLES.md))
.venv/bin/python research/monsoon_chain.py         # El Nino -> drought -> farm output -> stocks (~10 s)
.venv/bin/python research/retail_waves.py          # Google Trends retail interest vs next 6-24 months (~35 s)
.venv/bin/python research/wild_ideas.py           # credit/dollar, lead-lag, Hindu calendar, cricket, geomagnetic storms, frozen cycles, Nifty birth chart (~2 min) ([WILD_IDEAS.md](WILD_IDEAS.md))
.venv/bin/python research/cycle_strength.py        # relaxed 5-method cycle scan, 5 markets (~5 min); add --calibrate for the fake-market check (~15 min) ([CYCLE_STRENGTH.md](CYCLE_STRENGTH.md))
.venv/bin/python research/fetch_participant_oi.py  # NSE participant-wise F&O open interest, daily from 2012 (~8 min first time, then only new days)
.venv/bin/python research/fii_positioning.py       # FII/retail futures and option positioning extremes vs next 5-60 days (~5 s) ([POSITIONING.md](POSITIONING.md))
.venv/bin/python research/move_index.py           # US bond volatility (MOVE) spikes and turns vs next 5-60 days, Nifty and Sensex (~5 s) ([MOVE_INDEX.md](MOVE_INDEX.md))
.venv/bin/python research/effect_leaderboard.py    # every p-value in research/out, uncorrected, on one leaderboard
```

## Data

NSE publishes index history at https://www.niftyindices.com/reports/historical-data (one year per query). It was pulled with the `nse-index-data` skill in Claude's built-in browser:
- daily closes from 3 Jul 1990 (open/high/low blank before the mid-1990s)
- daily P/E, P/B and dividend yield from Jan 1999
- daily total return index from Jun 1999

The browser pane can't save downloads, so the data came out in a compact text encoding (`data/nse/*.txt`). [`nse_decode.py`](nse_decode.py) turns it into:
- `data/nse/nifty50_close_daily.csv`: 8,852 daily closes
- `data/nse/nifty50_monthly_valuation.csv`: month-end P/E, P/B, dividend yield, TRI

Each series is checked against a count-and-sum checksum taken in the browser. The daily closes match Yahoo's ^NSEI exactly where the two overlap (2007–2026). `data/` is git-ignored like the rest of the cache.
