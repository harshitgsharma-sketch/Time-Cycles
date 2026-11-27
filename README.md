# Time Cycles

Research into whether markets, economies and world events move in repeating rhythms, and which of those rhythms survive honest testing.

A local dashboard covers ten areas. Each claimed cycle is compared against noise that mimics the data (random walks with the same momentum for prices, red noise for indices) and must clear a strict bar that allows for checking hundreds of cycle lengths at once.

| # | Area | Main data |
|---|------|-----------|
| 1 | Cycle lab: how to tell a real cycle from noise | Synthetic, seeded |
| 2 | Economic waves: Kitchin, Juglar, Kuznets, Kondratiev | OECD industrial production, NBER dates, Shiller |
| 3 | Credit and debt cycles | BIS credit-to-GDP and credit gap, banking crises |
| 4 | Monetary and liquidity cycles | BIS policy rates, Treasury yields, CPI, dollar index |
| 5 | Market price-and-time cycles (Hurst) plus calendar tests (presidential cycle, seasonality) | Nifty 50, S&P 500, Shiller |
| 6 | Sentiment and crowd psychology | VIX, India VIX, Shiller CAPE |
| 7 | Sectors, commodities and property | Sector ETFs, World Bank commodities, Shiller home prices |
| 8 | Demographic and generational cycles | World Bank age data, Nikkei, Strauss–Howe |
| 9 | Geopolitics, empires and unrest | Maddison GDP, MARS war deaths (OWID) |
| 10 | Natural and astronomical cycles | SILSO sunspots, NOAA ENSO/AMO, Moon phase |

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python run.py                  # add --refresh to force fresh downloads, --only a2,a7 for some areas
python3 -m http.server 8777 --directory dashboard
```

Open http://localhost:8777. Downloads are cached in `data/` (not committed). A full run takes about a minute.

Tests for the statistics:

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q tests
```

See [IMPROVEMENTS.md](IMPROVEMENTS.md) for the critical review: 10 improvements per area, their priority, status, and how the conclusions changed.

## Layout

- `cycles/sources.py`: fetchers for every dataset, with caching
- `cycles/stats.py`: spectral test vs noise, turning points, permutation tests
- `cycles/page.py`: builds chart/table panels and writes `dashboard/data/*.js`
- `cycles/analysis.py`, `cycles/data.py`: the market (area 5) analysis
- `areas/aN_*.py`: one module per area, each returning its page (`a5_calendar.py` is area 5's calendar-tests page)
- `run.py`: runs all areas and writes the hub
- `dashboard/`: `index.html` (hub), `area.html?id=aN` (areas), `market.html` (area 5), `area.html?id=a5b` (calendar tests)
- `tests/`: checks for the statistics

## Known gaps

- FRED blocks scripted downloads from this setup, so US M2 money supply and Moody's credit spreads are not included.
- Shiller's dataset currently ends in 2023, and the OECD production series in late 2023.

Research tool, not trading advice.
