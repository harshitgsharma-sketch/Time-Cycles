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

### Where the data came from

`data/` isn't committed, so two committed files record what it held:
- `provenance/downloads.jsonl`: append-only and hash-chained. Each new version of a downloaded file adds one line: file, source URL, time fetched (UTC), SHA-256, size and last date covered. Re-downloading identical bytes adds nothing.
- `provenance/last_run.json`: written by `run.py`. For each area, the cached files it read and their SHA-256, so a published verdict can be traced to its exact inputs. `"recorded": false` means the file was cached before the ledger existed; run with `--refresh` to record it.

Check them with `.venv/bin/python -m cycles.provenance verify` (the chain) and `... check` (does `data/` match the latest recorded hashes?).

## Tests and CI

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q tests                 # everything, about 7 minutes
.venv/bin/python -m pytest -q tests -m "not slow"   # the quick checks only, under a minute
```

- `tests/test_stats.py`, `test_court.py`, `test_ledger.py`, `test_ledger_stamps.py`: the statistics, the Cycle Court, the sealed forward ledger and its public timestamps.
- `tests/test_site.py`, `test_guide_calc.py`: every dashboard is published with the shared bar and the light chart bundle; the calculator's rules and its agreement with the survivor study.
- `tests/test_provenance.py`, `test_freshness.py`, `test_fade_check.py`: the download ledger, the old-data flags, and the rule that every claim that holds up has a fade check or a stated exemption.
- `tests/test_golden_verdicts.py`: re-runs all ten areas and eight pre-registered studies offline on frozen data (`tests/fixtures/area_data.tar.xz`) and fails if any verdict changes from `tests/fixtures/golden_verdicts.json`. If a change is meant to move a verdict, rebuild with `.venv/bin/python tests/fixtures/make_fixtures.py` and say in the commit which verdicts moved.
- Tests never download anything: `tests/conftest.py` blocks connections to other hosts.
- GitHub Actions runs the suite on Python 3.12 for every push and pull request (`.github/workflows/tests.yml`). The Pages workflow runs the same tests first and publishes only if they pass.
- On pull requests, CI also checks that `research/ledger/predictions.jsonl` and `provenance/downloads.jsonl` only grew: no existing line may change or disappear.

## Publish it

`dashboard/` is a complete static site (data files included; Plotly's cartesian bundle loads from cdnjs), so any static host can serve it as-is. Charts are drawn as they scroll near view; if Plotly can't load (offline, blocked), each chart says so and the text, tables and verdicts still work.

GitHub Pages, using the included workflow `.github/workflows/pages.yml`:

1. One time: repo **Settings → Pages → Build and deployment → Source: GitHub Actions**.
2. Push to `main` or `feat/market-cycle-dashboard` (or run **Actions → Publish dashboard → Run workflow**). The tests run first; a failing test stops the publish.
3. The site appears at https://harshitgsharma-sketch.github.io/Time-Cycles/

`scripts/build_site.sh` assembles what gets published: `dashboard/` at the root and each separate dashboard in its own folder, so existing links keep working. Preview it locally with `sh scripts/build_site.sh _site && python3 -m http.server 8778 --directory _site`.

**One front door.** The six separate dashboards below are listed on the home page and in the sidebar. Each loads `dashboard/assets/frontdoor.js`, a bar at the top with a way home, the other dashboards and site-wide search. Search (`dashboard/assets/search.js`) covers pages, dashboards, areas, every claim, today's readings and the glossary.

The same workflow also publishes **Period Patterns** (`period-patterns/`), a separate dashboard of week-to-week, month-to-month, quarter-to-quarter and year-to-year patterns in the Nifty 50 and five stocks. It appears at https://harshitgsharma-sketch.github.io/Time-Cycles/period-patterns/. To refresh it, run `research/period_patterns.py`, then `research/build_period_dashboard.py`, and commit `period-patterns/data.js` (see [period-patterns/README.md](period-patterns/README.md)).

Five more separate dashboards are published the same way:
- **Nifty Horizons** (`nifty-horizons/`) at https://harshitgsharma-sketch.github.io/Time-Cycles/nifty-horizons/. It covers how one week, month, quarter or year relates to the next, and holding-period odds. Refresh with `research/broad_lens.py`, then `research/build_horizons_dashboard.py` (see [nifty-horizons/README.md](nifty-horizons/README.md)).
- **Seasons and Turns** (`seasons-turns/`) at https://harshitgsharma-sketch.github.io/Time-Cycles/seasons-turns/. It covers best and worst months, weeks, quarters and years, and turning-point timing. Refresh with `research/seasons_turns.py`, `research/march_oos.py`, then `research/build_seasons_dashboard.py` (see [seasons-turns/README.md](seasons-turns/README.md)).
- **Nifty Long Run** (`nifty-long-run/`) at https://harshitgsharma-sketch.github.io/Time-Cycles/nifty-long-run/. It tests 29 signals against the next 3–5 years; only valuation (dividend yield and P/B) survives, as a walk-forward valuation gate. Refresh with `research/fetch_nifty_ohlc.py`, `research/multi_year.py`, then `research/build_longrun_dashboard.py` (see [nifty-long-run/README.md](nifty-long-run/README.md)).
- **Nifty Calendar** (`nifty-calendar/`) and **Stock Calendar** (`stock-calendar/`): the earlier calendar dashboards that Period Patterns replaced, now published too so old links work (see their READMEs).

To refresh the numbers before publishing: `.venv/bin/python run.py --refresh`, check locally, commit `dashboard/data/`, push.

See [IMPROVEMENTS.md](IMPROVEMENTS.md) for the critical review: 10 improvements per area, their priority, status, and how the conclusions changed.

## Site structure

- **Ten new tests** (`lab.html`): the December 2026 studies, pre-registered in [research/PREREGISTRATION.md](research/PREREGISTRATION.md); data from `areas/lab_page.py`
- **Cycle Court** (`court.html`): try any timing claim in the browser against every shift of the calendar; same test as `research/cycle_court.py`
- **Forward ledger** (`ledger.html`): dated, hash-chained predictions, run every weekday at 20:00 IST by `.github/workflows/ledger.yml`:
  - **grade:** results are appended with the SHA-256 of the prices used;
  - **issue:** new predictions, including rule-based forecasts from findings that hold up (Halloween, India VIX across the Budget, and the Nifty's 3-year odds by P/B decile);
  - **timestamp:** the chain head is stamped into Bitcoin through OpenTimestamps (`research/ledger/stamps/`; check with `python research/ledger_stamps.py verify`);
  - **check, commit, republish:** the job checks that nothing old changed, then commits and republishes.
- **Findings** (`index.html`): every claim grouped by verdict (holds up / partly / doesn't / can't be tested), one plain sentence each
- **Where we are now** (`now.html`): today's readings with a trust label
- **What works for an Indian investor** (`guide.html`): the short list of findings that hold up (live verdicts), what the survivor study found tax and costs leave of timing, what doesn't work, and a calculator that compares holding an index fund with a timing strategy after trading costs, STCG/LTCG, the LTCG exemption, slab tax and cess. Every rate can be edited. Numbers come from `dashboard/data/guide.js` (written by `run.py` from `research/out/survivor_stack.json`); the calculator is `dashboard/assets/guide-calc.js`, tested in `tests/test_guide_calc.py`. Research tool, not advice.
- **Creator track records** (`creators.html`): every scored YouTube and TV forecaster on one board (hit rate vs staying long, a shuffle p-value, a verdict) and every call. Built by `research/creator_board.py` from the scored calls; the stances (`research/creators/stances.csv`, also downloadable from the page) and grades (`research/creators/grades.csv`) use Asset-Classes' `knowledge/creator-stances.csv` and `research/creators/grades.csv` columns, with ids `TC-0001`… (repository-qualified as `time-cycles:TC-0001`), Asset-Classes item ids where it has the asset and a `TC_` prefix where it doesn't
- **Real cycle or noise?** (`noise.html`): an interactive explainer. Find a "cycle" in a coin-flip price, try to tell a planted cycle from chance, then watch the spectral test, noise band and strict bar decide as you strengthen a planted cycle. The test is `dashboard/assets/noise.js`, checked in `tests/test_noise_explainer.py`
- **Cycle Court** (`court.html`): every claim has its own link (`?claim=…`) and a downloadable PNG verdict card; the home page shows a claim of the week
- **Working paper** (`paper/working-paper.md`): a draft write-up, not submitted. Its tables are generated by `paper/build.py` from the results and checked by `tests/test_paper.py`
- **All claims** (`claims.html`): search and filter by verdict, market, time scale and area; filters live in the URL so views can be shared
- **Cycle map** (`map.html`): every cycle on one log time scale, coloured by verdict
- **Area pages** (`area.html?id=aN`): verdict → today at a glance (readings with trust labels, or a note when an area has none) → now → the evidence that settles it → supporting detail → method (collapsed); India/US switch; link to any chart with `#`
- **Glossary** and **What changed & data dates** (findings history, dataset freshness)

## Layout

- `cycles/sources.py`: fetchers for every dataset, with caching
- `cycles/stats.py`: all shared statistics: spectral test vs noise, turning points, permutation tests, plus the regression, null, Holm/BH, meta-analysis, GARCH and Sharpe tools of the pre-registered studies (`research/lab.py` re-exports them)
- `cycles/provenance.py`: the download ledger (`provenance/`); `cycles/freshness.py`: flags verdicts resting on old data
- `research/fade_check.py`: is each claim that holds up getting weaker? `research/replication.py`: the surviving claims re-run in 15 more markets ([research/REPLICATION.md](research/REPLICATION.md))
- `cycles/page.py`: builds chart/table panels and writes `dashboard/data/*.js`
- `cycles/analysis.py`, `cycles/data.py`: the Hurst-cycle analysis used by area 5
- `cycles/history.py`: findings that changed after reviews
- `areas/aN_*.py`: one module per area, each returning its page, plain-language takeaway, claims and current readings
- `run.py`: runs all areas and writes the hub
- `dashboard/`: the static site; `assets/render.js` (shared template, meters, glossary, freshness, lazy charts), `assets/search.js` (site search and site map), `assets/frontdoor.js` (the bar on the separate dashboards), `assets/guide-calc.js` (the tax and costs calculator), `assets/glossary.js`, `data/hub.js` (all claims and readings)
- `scripts/build_site.sh`: assembles the published site (used by the Pages workflow)
- `tests/`: checks for the statistics, the ledger and the golden verdicts; `tests/fixtures/` holds the frozen data

## Known gaps

- US M2 money supply and credit spreads come from FRED's official API. They appear only when a free API key is set as `FRED_API_KEY` (locally an environment variable; in GitHub Actions a repo secret of that name). Without it those panels are skipped and the page says so. FRED's website download refuses scripts, and the code doesn't try to get around that.
- NOAA's AMO index stopped in January 2023 (its source, Kaplan SST, ended), so the AMO claim is flagged as resting on old data. Shiller's data now comes from shillerdata.com and OECD industrial production from OECD's SDMX API; both are current.
- Any verdict that rests on data more than about 12 months old is flagged on the site ("Data check: …"; see `cycles/freshness.py`). Series that end by design (MARS war deaths, Maddison GDP) are exempt.

Research tool, not trading advice.
