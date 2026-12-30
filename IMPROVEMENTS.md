# Critical review: 10 improvements per area

Each area was reviewed for three kinds of weakness, in this order of importance:

1. **Wrong or overstated conclusions:** look-ahead bias, overlapping samples, multiple testing, weak noise models.
2. **Too little evidence:** one country, few events, and no robustness checks.
3. **Missing context or usability:** no "where are we now", unclear charts.

Priorities: **High** = the current verdict could be wrong or overstated, or the fix greatly increases the evidence. **Medium** = a meaningful extra test or context. **Low** = nice to have, or blocked by data.

Status: ✅ done · ⏳ backlog · ⛔ blocked (data not available here)

## Cross-cutting

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| X1 | Unit tests for the statistics (planted cycle found, random walk mostly rejected, turning points, permutation p-values) | High | ✅ |
| X2 | Area 5 still uses the old noise test (no momentum, no strict bar), so it is inconsistent with the other nine areas | High | ✅ |

## Repo upgrades

Trust, evidence and usefulness of the repo as a whole (December 2026 review). Done in groups, one pull request each.

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| T1 | Run the tests in CI on every push and pull request, and publish the dashboard only after they pass | High | ✅ |
| T2 | Golden verdict tests: freeze every area's claim verdicts and the pre-registered studies' calls on committed fixture data, so a refactor that flips one fails | High | ✅ |
| T3 | Provenance ledger for downloaded series (source, date fetched, hash), and which inputs each area's verdicts came from | High | ✅ |
| T4 | Scheduled, append-only grading of the forward ledger (weekdays, with the price file's hash in every result) | High | ✅ |
| T5 | "Where are we now" cards on the area pages: today's readings with trust labels at the top of each area, or a note when it has none | Medium | ✅ |
| T6 | Work through the open backlog items in this file | Medium | ⏳ |
| T7 | One shared stats module: `research/lab.py`'s statistics moved into `cycles/stats.py` (lab re-exports them; existing functions unchanged) | Medium | ✅ |
| T8 | Automatic fade check for every claim that holds up, or a stated exemption; a test enforces it (`research/fade_check.py`) | Medium | ✅ |
| T9 | Publishing from `feat/market-cycle-dashboard`: kept, because it is the default branch and no `main` exists; publishing now waits for the tests | High | ✅ |
| T10 | Cut the dashboard's page weight: Plotly's cartesian bundle (361 KB vs 971 KB compressed), charts drawn as they near view, exported numbers to 6 significant digits (about 8% smaller data), and an offline note when charts can't load | Low | ✅ |
| A2 | Current data: Shiller from shillerdata.com, OECD production from the SDMX API, World Bank commodities from the live link, FRED through its API when a key is set; old-data flags on verdicts | High | ✅ |
| A3 | Public timestamps for the ledger (OpenTimestamps, with a verify command) and monthly rule-based forecasts from claims that hold up | High | ✅ |
| A4 | Replication of 12 surviving claims in 15 more markets, pre-registered (#11), Holm across markets ([research/REPLICATION.md](research/REPLICATION.md)) | High | ✅ |
| B5 | One front door: every dashboard published and listed, a shared bar with a way home and search on the separate dashboards, site-wide search in the sidebar, old URLs unchanged | High | ✅ |
| B6 | "What works for an Indian investor" guide with a tax and costs calculator (research tool, not advice) | High | ✅ |
| C7 | Cycle Court: shareable claim links (`court.html?claim=…`), a downloadable PNG verdict card, and a claim of the week on the home page | Medium | ✅ |
| C8 | Creator track-record board (`creators.html`), with the stances and grades as CSV in Asset-Classes' format (`research/creator_board.py` → `research/creators/`) | Medium | ✅ |
| C9 | Interactive "Real cycle or noise?" explainer (`noise.html`): spot the cycle in chance, a real-or-noise quiz, and the spectral test with its noise band and strict bar run in the browser | Medium | ✅ |
| C10 | Working-paper draft (`paper/`), with every table generated from the results and a test that it is current; not submitted | Medium | ✅ |
| A5 | Rename the default branch to `main` (steps prepared in the Group A pull request; the owner does it) | Medium | ⏳ |

## Area 1 · Cycle lab

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | Strict-bar false-positive rate came out at 8%, above the 5% target, because too few random series were used. Use more and calibrate | High | ✅ |
| 2 | Power curve: how big must a cycle be before the test finds it? (detection rate vs amplitude) | High | ✅ |
| 3 | Show uncertainty (95% interval) on the false-positive rates, not bare percentages | High | ✅ |
| 4 | Drifting cycles: real cycles wobble in length. Show how detection drops when the period drifts | Medium | ✅ |
| 5 | Show the spectrum of the smoothed-noise series, so the Slutsky–Yule trap appears as a false peak | Medium | ✅ |
| 6 | Detection vs data length (number of repeats) | Medium | ⏳ |
| 7 | Out-of-sample demo on synthetic data | Low | ⏳ |
| 8 | Interactive sliders for amplitude and noise (the planted-cycle slider on `noise.html`) | Low | ✅ |
| 9 | Demonstrate Hurst's "summation" (two cycles adding) | Low | ⏳ |
| 10 | Visual explainer contrasting random walk and red noise | Low | ⏳ |

## Area 2 · Economic waves

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | Only one country was tested. Add UK, Japan, Germany, France, Canada and Italy: a real wave should appear across economies | High | ✅ |
| 2 | Replace "expansions vary" with a duration-dependence test: does the chance of recession rise as an expansion ages? | High | ✅ |
| 3 | Robustness: run the test under a second noise model (red noise on monthly growth) | High | ✅ |
| 4 | Show contraction lengths alongside expansions | Medium | ✅ |
| 5 | Band-pass filter to show the Juglar component through time | Medium | ⏳ |
| 6 | Kondratiev: add long-run commodity and wholesale prices | Low | ⏳ |
| 7 | Fresher production data (the OECD series ends in 2023) | Low | ⛔ |
| 8 | Kuznets via housing starts | Low | ⛔ |
| 9 | Recession-probability model | Low | ⏳ |
| 10 | Sub-period stability (pre- vs post-1945 spectra) | Medium | ⏳ |

## Area 3 · Credit and debt

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | Only 6 crises in 5 countries were tested. Use all 44 BIS countries and the Laeven–Valencia crisis list | High | ✅ |
| 2 | The +10 threshold and 3-year window were arbitrary. Use AUROC (the standard early-warning score) and a threshold/window grid | High | ✅ |
| 3 | 2020–21 COVID GDP collapse distorts every gap, so exclude those quarters from the signal test | High | ✅ |
| 4 | Current ranking of countries by credit gap | Medium | ✅ |
| 5 | Debt service ratio (BIS) as a second predictor | Medium | ⏳ |
| 6 | Property prices plus credit as a Borio-style financial-cycle composite | Medium | ⏳ |
| 7 | Credit-gap spectrum under red noise | Medium | ⏳ |
| 8 | Household vs corporate credit split | Low | ⏳ |
| 9 | Distribution of lead times | Low | ⏳ |
| 10 | Minsky-stage classification | Low | ⏳ |

## Area 4 · Monetary and liquidity

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | "14 of 25 hiking cycles were followed by a recession" was never compared with chance. Add the base rate for a random month | High | ✅ |
| 2 | Same for inversions: compare the hit rate with the base rate, and count false alarms | High | ✅ |
| 3 | "Where are we now" tiles: current curve, months since last inversion, current Fed phase | High | ✅ |
| 4 | Persistence of high inflation: once above 5%, how long does it last? | Medium | ✅ |
| 5 | Lead-time chart for inversions | Medium | ⏳ |
| 6 | Real policy rate (policy minus inflation) | Medium | ⛔ (CPI to 2023 only) |
| 7 | US M2 money supply and the liquidity cycle | Medium | ⛔ (FRED blocked) |
| 8 | India yield curve | Low | ⛔ |
| 9 | Policy-rate spectrum | Low | ⏳ |
| 10 | Dollar cycle vs emerging-market stocks | Low | ⏳ |

## Area 5 · Market price-and-time cycles

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | Use the momentum-aware noise test (as X2) | High | ✅ |
| 2 | Use the strict bar: the S&P "16-week cycle beats noise" only cleared the per-length band | High | ✅ |
| 3 | Test the presidential cycle and the 4-year cycle (Shiller data since 1871) | High | ✅ |
| 4 | Seasonality tests ("Sell in May", month-of-year), with a multiple-testing correction | High | ✅ |
| 5 | Cross-market check: Nikkei, DAX, FTSE, gold | Medium | ⏳ |
| 6 | Stability: does a cycle persist across sub-periods? | Medium | ⏳ |
| 7 | Walk-forward backtest with several splits | Medium | ⏳ |
| 8 | Nifty history before 2007 (NSE data) | Low | ⛔ |
| 9 | Hurst harmonic-ratio test | Low | ⏳ |
| 10 | Move the market page onto the shared renderer | Low | ⏳ |

## Area 6 · Sentiment

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | VIX test used overlapping 3-month returns, which inflates significance. Use non-overlapping quarters | High | ✅ |
| 2 | Look-ahead bias: VIX quintiles and the pendulum used full-history percentiles. Use past-only percentiles | High | ✅ |
| 3 | The pendulum was never tested. Add forward returns by pendulum reading | High | ✅ |
| 4 | CAPE regression line and implied 10-year return at the last CAPE | Medium | ✅ |
| 5 | Mark the current reading on the pendulum chart | Medium | ✅ |
| 6 | India valuation (Nifty P/E from NSE) | Medium | ⏳ |
| 7 | Put/call ratio and investor surveys. Derivatives positioning (NSE participant OI, FII/client futures and option longs) done in [POSITIONING.md](research/POSITIONING.md); surveys still unavailable | Low | ✅ |
| 8 | Drawdown-based fear measure | Low | ⏳ |
| 9 | Market breadth | Low | ⛔ |
| 10 | Real-time CAPE beyond 2023 | Low | ⛔ |

## Area 7 · Sectors, commodities and property

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | 1 of 9 sectors passing at p < 0.05 is what chance gives. Apply a Holm correction | High | ✅ |
| 2 | Publication lag: industrial production comes out mid-month for the previous month. Lag the phase 2 months, not 1 | High | ✅ |
| 3 | Measure the spacing of US home-price peaks directly (mean and spread) | High | ✅ |
| 4 | International property prices (BIS) to test the 18-year cycle across countries | Medium | ⏳ |
| 5 | Commodity spectrum for short (3–7 year) cycles | Medium | ✅ |
| 6 | Commodities-to-stocks ratio over the long run | Medium | ⏳ |
| 7 | Mark significant cells in the heatmap | Medium | ⏳ |
| 8 | A phase signal that runs past 2023 | Medium | ⛔ |
| 9 | India sector rotation (NSE indices) | Low | ⏳ |
| 10 | Real commodity prices beyond 2023 | Low | ⛔ |

## Area 8 · Demographics

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | Only 10 data points. Add Germany, UK, France, Korea and India with their stock indices, using 5-year windows | High | ✅ |
| 2 | Bootstrap confidence interval for the correlation | High | ✅ |
| 3 | Sensitivity to the age band (40–49 vs 45–49) | Medium | ⏳ |
| 4 | Old-age dependency vs real interest rates (Goodhart–Pradhan) | Medium | ⏳ |
| 5 | Population projections to 2050 | Medium | ⏳ |
| 6 | Crisis-spacing regularity in Strauss–Howe vs random | Medium | ✅ |
| 7 | Schlesinger political-cycle timeline | Low | ⏳ |
| 8 | Births and fertility waves | Low | ⏳ |
| 9 | Migration | Low | ⏳ |
| 10 | Country-level fixed effects in the test | Low | ⏳ |

## Area 9 · Geopolitics

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | Regularity test: are leadership eras and global wars more evenly spaced than random events? | High | ✅ |
| 2 | Robustness: the war spectrum is dominated by the world wars. Test it with ranks and without 1914–45 | High | ✅ |
| 3 | Use war onsets, not just deaths | Medium | ⏳ |
| 4 | Add Russia/USSR to GDP shares | Medium | ✅ |
| 5 | Levy's list of great-power wars | Medium | ⏳ |
| 6 | Turchin's US political-violence data | Low | ⛔ |
| 7 | Military spending shares | Low | ⏳ |
| 8 | Dalio's "big cycle" indicators | Low | ⏳ |
| 9 | Reserve-currency shares (IMF COFER) | Low | ⏳ |
| 10 | Mark GDP data years only (avoid implying annual data) | Low | ✅ |

## Area 10 · Natural cycles

| # | Improvement | Priority | Status |
|---|-------------|----------|--------|
| 1 | Jevons' sunspot theory: do recessions start more often at certain solar phases? | High | ✅ |
| 2 | ENSO's effect on agricultural commodity prices (the one plausible natural → market channel) | High | ✅ |
| 3 | Current solar cycle 25 status and expected next minimum | High | ✅ |
| 4 | Lunar test on the Nifty as well (cross-market) | Medium | ✅ |
| 5 | Lunar test window sensitivity | Low | ⏳ |
| 6 | AMO vs drought and commodity prices | Low | ⏳ |
| 7 | Chizhevsky: solar activity vs unrest | Low | ⏳ |
| 8 | Gann planetary cycles | Low | ⏳ |
| 9 | Geomagnetic storms vs returns | Low | ⛔ |
| 10 | Seasonal affective / day-length effect | Low | ⏳ |

## What the fixes changed

Several conclusions moved once the weaknesses were fixed, which is why the fixes were prioritised:

| Area | Before | After |
|------|--------|-------|
| 1 | Strict bar let through 8% of random walks | Calibrated to 5% (95% interval 3–8%); cycles must be ~2.7× a week's move to be found reliably |
| 2 | "Kitchin strongest" (US only) | No classic wave clears the strict bar in any of 7 economies; recession risk rises only modestly with expansion age |
| 3 | Credit gap warned before 1 of 6 crises | Across 44 countries and 34 crises, AUROC 0.67: a modest but real warning light |
| 4 | "7 of 8 recessions preceded" (no baseline) | 8 of 10 inversions led to recession vs 26% for a random month (p < 0.001); hiking cycles only marginal (p ≈ 0.03) |
| 5 | S&P "16-week cycle beats noise" | Beats only the loose band. Apparent "4-year cycle" regularity (p = 0.001) was an artifact of how lows were detected; against a fair null p = 0.41. Sell in May since 1950 just misses after correction (adjusted p 0.051) |
| 6 | US VIX quintiles significant (p = 0.02) | With no look-ahead and non-overlapping quarters, no short-term fear gauge shows a reliable edge; CAPE remains strong (−0.54) |
| 7 | 1 of 9 sectors rotate | 0 of 9 after correcting for nine tests |
| 8 | Dent spending-wave correlation 0.65 (10 points) | 0.15 across 8 countries and 53 points; 95% interval includes zero |
| 9 | ~50-year war wave rejected | Still rejected under ranks and capped extremes |
| 10 | Solar and Moon market links rejected | Also rejected: Jevons' sunspot–recession link, Moon on Nifty, ENSO → farm prices (p = 0.06) after correction |
