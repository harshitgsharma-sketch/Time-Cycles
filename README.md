# Time Cycles

Research into whether markets, economies and world events move in repeating rhythms, and which of those rhythms survive honest testing.

## Market Cycle Dashboard (first module)

Looks for Hurst-style price cycles (20-week, 40-week, 18-month, 54-month) in the Nifty 50 and S&P 500. Every cycle is checked against random walks built from the same weekly moves, so a cycle only counts if it beats noise.

Panels: price with cycle lows · cycle strength vs noise · cycle status table · combined projection · out-of-sample test.

### Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python run.py            # add --refresh to force a fresh download
python3 -m http.server 8777 --directory dashboard
```

Then open http://localhost:8777. Data comes from Yahoo Finance (price index, no dividends) and is cached in `data/` for 12 hours.

### Layout

- `cycles/data.py`: downloads and caches daily closes
- `cycles/analysis.py`: spectrum, noise test, cycle lows, projection, backtest
- `run.py`: runs everything and writes `dashboard/data.js`
- `dashboard/index.html`: the page (Plotly)

Research tool, not trading advice.
