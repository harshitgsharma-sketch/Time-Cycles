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

## Tests and CI

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q tests                 # everything, about 7 minutes
.venv/bin/python -m pytest -q tests -m "not slow"   # the quick checks only, under a minute
```

- `tests/test_stats.py`, `test_court.py`, `test_ledger.py`: the statistics, the Cycle Court and the sealed forward ledger.
- `tests/test_golden_verdicts.py`: re-runs all ten areas and eight pre-registered studies offline on frozen data (`tests/fixtures/area_data.tar.xz`) and fails if any verdict changes from `tests/fixtures/golden_verdicts.json`. If a change is meant to move a verdict, rebuild with `.venv/bin/python tests/fixtures/make_fixtures.py` and say in the commit which verdicts moved.
- Tests never download anything: `tests/conftest.py` blocks connections to other hosts.
- GitHub Actions runs the suite on Python 3.12 for every push and pull request (`.github/workflows/tests.yml`). The Pages workflow runs the same tests first and publishes only if they pass.

## Publish it

`dashboard/` is a complete static site (data files included; Plotly loads from cdnjs), so any static host can serve it as-is.

GitHub Pages, using the included workflow `.github/workflows/pages.yml`:

1. One time: repo **Settings → Pages → Build and deployment → Source: GitHub Actions**.
2. Push to `main` or `feat/market-cycle-dashboard` (or run **Actions → Publish dashboard → Run workflow**). The tests run first; a failing test stops the publish.
3. The site appears at https://harshitgsharma-sketch.github.io/Time-Cycles/

The same workflow also publishes **Period Patterns** (`period-patterns/`), a separate dashboard of week-to-week, month-to-month, quarter-to-quarter and year-to-year patterns in the Nifty 50 and five stocks. It appears at https://harshitgsharma-sketch.github.io/Time-Cycles/period-patterns/, with no links to or from Time Cycles. To refresh it, run `research/period_patterns.py`, then `research/build_period_dashboard.py`, and commit `period-patterns/data.js` (see [period-patterns/README.md](period-patterns/README.md)).

Three more separate dashboards are published the same way:
- **Nifty Horizons** (`nifty-horizons/`) at https://harshitgsharma-sketch.github.io/Time-Cycles/nifty-horizons/. It covers how one week, month, quarter or year relates to the next, and holding-period odds. Refresh with `research/broad_lens.py`, then `research/build_horizons_dashboard.py` (see [nifty-horizons/README.md](nifty-horizons/README.md)).
- **Seasons and Turns** (`seasons-turns/`) at https://harshitgsharma-sketch.github.io/Time-Cycles/seasons-turns/. It covers best and worst months, weeks, quarters and years, and turning-point timing. Refresh with `research/seasons_turns.py`, `research/march_oos.py`, then `research/build_seasons_dashboard.py` (see [seasons-turns/README.md](seasons-turns/README.md)).
- **Nifty Long Run** (`nifty-long-run/`) at https://harshitgsharma-sketch.github.io/Time-Cycles/nifty-long-run/. It tests 29 signals against the next 3–5 years; only valuation (dividend yield and P/B) survives, as a walk-forward valuation gate. Refresh with `research/fetch_nifty_ohlc.py`, `research/multi_year.py`, then `research/build_longrun_dashboard.py` (see [nifty-long-run/README.md](nifty-long-run/README.md)).

To refresh the numbers before publishing: `.venv/bin/python run.py --refresh`, check locally, commit `dashboard/data/`, push.

See [IMPROVEMENTS.md](IMPROVEMENTS.md) for the critical review: 10 improvements per area, their priority, status, and how the conclusions changed.

## Site structure

- **Ten new tests** (`lab.html`): the December 2026 studies, pre-registered in [research/PREREGISTRATION.md](research/PREREGISTRATION.md); data from `areas/lab_page.py`
- **Cycle Court** (`court.html`): try any timing claim in the browser against every shift of the calendar; same test as `research/cycle_court.py`
- **Forward ledger** (`ledger.html`): dated, hash-chained predictions. Update monthly with `research/ledger.py resolve` then `issue`, and commit `research/ledger/` and `dashboard/data/ledger.js`
- **Findings** (`index.html`): every claim grouped by verdict (holds up / partly / doesn't / can't be tested), one plain sentence each
- **Where we are now** (`now.html`): today's readings with a trust label
- **All claims** (`claims.html`): search and filter by verdict, market, time scale and area; filters live in the URL so views can be shared
- **Cycle map** (`map.html`): every cycle on one log time scale, coloured by verdict
- **Area pages** (`area.html?id=aN`): verdict → now → the evidence that settles it → supporting detail → method (collapsed); India/US switch; link to any chart with `#`
- **Glossary** and **What changed & data dates** (findings history, dataset freshness)

## Layout

- `cycles/sources.py`: fetchers for every dataset, with caching
- `cycles/stats.py`: spectral test vs noise, turning points, permutation tests
- `cycles/page.py`: builds chart/table panels and writes `dashboard/data/*.js`
- `cycles/analysis.py`, `cycles/data.py`: the Hurst-cycle analysis used by area 5
- `cycles/history.py`: findings that changed after reviews
- `areas/aN_*.py`: one module per area, each returning its page, plain-language takeaway, claims and current readings
- `run.py`: runs all areas and writes the hub
- `dashboard/`: the static site; `assets/render.js` (shared template, meters, glossary, freshness), `assets/glossary.js`, `data/hub.js` (all claims and readings)
- `tests/`: checks for the statistics, the ledger and the golden verdicts; `tests/fixtures/` holds the frozen data

## Known gaps

- FRED blocks scripted downloads from this setup, so US M2 money supply and Moody's credit spreads are not included.
- Shiller's dataset currently ends in 2023, and the OECD production series in late 2023.

Research tool, not trading advice.
