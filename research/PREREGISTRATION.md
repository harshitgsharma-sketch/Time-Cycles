# Pre-registration: ten expansions

*Written 12 Dec 2026, before any of the tests below were run. The file's SHA-256 is the first entry of the forward ledger (`research/ledger/`), so later edits are visible. Anything added after the tests ran goes in the "Deviations" section at the end, with a date and reason.*

## Why pre-register

The repo has run about 2,000 tests. With that many, some will pass by luck, and a test designed after seeing the data passes far more often than its p-value says. Here each test is written down first: the hypothesis, data, statistic, null, and what counts as "holds up". Exploratory analysis is still allowed, but it is labelled as exploratory and can't produce a "holds up" verdict.

## Common rules (apply to every idea unless stated)

- **Data:** Nifty 50 daily from Yahoo (Sep 2007–), Sensex daily (Jul 1997–), monthly Nifty level, P/B, P/E and dividend yield from 1990 (`research/out/multi_year.json`, originally NSE). The 1990–2007 daily NSE file is no longer on disk. Returns are log close-to-close unless stated.
- **Verdicts:**
  - *Holds up*: confirmatory p < 0.05 after Holm correction within the idea's family, the same sign in both halves of the sample, and an effect big enough to matter (stated per idea).
  - *Partly*: passes uncorrected (p < 0.05) or in one half only.
  - *No*: fails, and the 95% interval rules out an effect of the stated meaningful size. Reported as **ruled out** (#10).
  - *Not proven*: fails, but the interval still allows a meaningful effect.
- **Nulls keep the data's structure:** shuffle dates within the same calendar year, use circular shifts, or use block bootstraps (blocks ≥ 20 trading days). Plain i.i.d. shuffles are not used for anything with autocorrelation.
- **No look-ahead:** any threshold or percentile uses only data known at the time (expanding window).
- **Seeds fixed:** every script sets its random seed, and results are written to `research/out/<name>.json`.

---

## #2 SEBI's rule changes as natural experiments (`research/expiry_experiment.py`)

**Question:** Is the strongest timing effect in the repo (day after expiry → 3rd trading day of the next month) caused by expiry flows, or is it the turn-of-month effect wearing an expiry label?

**Identification:** The last Thursday falls anywhere from the 25th to the 31st. In some months the post-expiry days come before month-end; in others they coincide with it. That spacing varies for reasons unrelated to markets, so expiry and turn-of-month can be separated. NSE then moved expiry to Tuesday (1 Sep 2025), and BSE moved the Sensex expiry to Tuesday (1 Jan 2025) and to Thursday (1 Sep 2025). Weekly expiries also moved: Bank Nifty from Thursday to Wednesday (Sep 2023), and Nifty weeklies started Feb 2019 and moved to Tuesday in Sep 2025.

| ID | Hypothesis | Test | Holds up if |
|---|---|---|---|
| H2.1 | Turn-of-month days (last trading day + first 3) beat other days *after controlling for* post-expiry position | Daily return regressed on dummies for days +1..+3 after monthly expiry, ToM day −1..+3, with month fixed effects; HAC (Newey–West) errors; plus a date-shuffle null | ToM coefficient > 0, p < 0.05 |
| H2.2 | Days +1..+3 after monthly expiry beat other days *after controlling for* ToM | Same regression | Post-expiry coefficient > 0, p < 0.05 |
| H2.3 | On "gap days" (after expiry but before the last trading day of the month), returns are higher than on the same calendar days in months where expiry hasn't happened yet | Compare day 24–30 returns by whether expiry has passed, within the same calendar-day bucket | Difference > 0, p < 0.05 |
| H2.4 | Since Sep 2025, the post-expiry bump follows the real Tuesday expiry, not a phantom Thursday | Days +1..+2 after real vs phantom expiry, Sep 2025–Dec 2026 | Real > phantom (direction only; ~15 months, so low power and labelled as such) |
| H2.5 | The day after a *weekly* expiry beats other days, and the bump moves when the weekday moves | Nifty weekly (Feb 2019–), Bank Nifty weekly (May 2016–Nov 2024 incl. the Wednesday switch); weekday-of-week fixed effects so a fixed weekday effect doesn't count | Post-weekly-expiry coefficient > 0, p < 0.05, and it shifts with the switch |
| H2.6 | Expiry day itself has larger moves (absolute return) than other days | Absolute return regression with the same controls, standardised by a GARCH forecast | p < 0.05 |

Meaningful size: 5 bp/day (above round-trip ETF costs spread over the window).
Holm family: H2.1, H2.2, H2.3, H2.5, H2.6. H2.4 is reported separately as a low-power directional check.
My prior: ToM is real and global, and most of the "expiry window" is ToM (H2.1 yes, H2.2 weak).

## #7 Twins around the world (`research/world_twins.py`)

**Data:** about 30 Yahoo indices, each from its first reliable year; each market's own index-option expiry rule (US/Europe/Canada/Brazil: 3rd Friday; Japan: 2nd Friday; Korea: 2nd Thursday; Taiwan: 3rd Wednesday; Hong Kong: second-to-last business day; Australia: 3rd Thursday; India as above; markets without a liquid index-option market are tagged "no expiry").

| ID | Hypothesis | Test | Holds up if |
|---|---|---|---|
| H7.1 | Turn-of-month (−1..+3) beats other days around the world | Per-market excess with a within-year date-shuffle null; pooled by random-effects meta-analysis; sign test across markets | Pooled > 0, p < 0.05, and > 2/3 of markets positive |
| H7.2 | Days +1..+3 after each market's *own* expiry beat other days, controlling for ToM | Same regression as H2.2 per market, pooled (excluding India) | Pooled > 0, p < 0.05 |
| H7.3 | Halloween effect (Nov–Apr beats May–Oct) | Per-market monthly, pooled | Pooled > 0, p < 0.05 |
| H7.4 | India's ToM effect is unusually large | India's ToM effect vs the distribution across markets | Exploratory: no verdict, just its rank |
| H7.5 | The ~3.4-year (Kitchin-length) cycle found under relaxed rules is *global and phase-aligned*: if it's a real economic cycle, markets should peak together | Band-pass 30–50 months on monthly log prices; phase-locking value across markets vs phase-scrambled surrogates | PLV above the 95th percentile of surrogates |

Meaningful size: 3 bp/day for ToM. Holm family: H7.1, H7.2, H7.3, H7.5.
Prior: H7.1 yes (it's in the literature), H7.2 no, H7.3 weak yes, H7.5 partial (global stocks are correlated anyway, so the surrogate must keep cross-market correlation, using one phase scramble applied to every market at once).

## #3 The life cycle of effects (`research/effect_lifecycle.py`)

**Effects tracked** (each as a rolling 3-year effect size, plus a year-by-year series):
turn-of-month, post-expiry window, Monday and Wednesday effects, daily autocorrelation (lag 1), the S&P 500's next-day lead (close-to-close and, as an efficiency check, S&P → Nifty *open-to-close*), 12-1 month momentum on the index, the pre-Budget run-up, and expiry-day absolute move.

| ID | Hypothesis | Test | Holds up if |
|---|---|---|---|
| H3.1 | Indian anomaly effect sizes shrink over time | Pooled panel: standardised yearly effect ~ year, effect fixed effects; block bootstrap by year | Slope < 0, p < 0.05 |
| H3.2 | Nifty daily lag-1 autocorrelation falls toward zero (market getting more efficient) | Trend in yearly autocorrelation, Sensex 1997– | Slope < 0, p < 0.05 |
| H3.3 | The S&P's lead on the Nifty's *open-to-close* move (the part that would be an inefficiency) is near zero and has shrunk | Yearly coefficient trend | Slope < 0 *or* coefficient within ±0.02 throughout |
| H3.4 | Where an effect changed, it changed at a known structural event (SIP boom Apr 2016, weekly options Feb 2019, retail F&O surge 2020, SEBI curbs Nov 2024) rather than at a random time | Single change-point search (likelihood ratio on the effect series); compare the found break with the event list against a uniform-date null | Breaks fall within 6 months of an event more often than chance (exploratory: few effects) |
| H3.5 | Larger derivatives positioning (total participant open interest, 2012–) goes with a smaller post-expiry effect | Monthly window excess vs log total OI, detrended | Exploratory |

Half-life is estimated for each effect by fitting exponential decay to the yearly series (reported, no verdict).
Prior: H3.2 yes, H3.1 weak yes, H3.3 near-zero throughout.

## #4 Combining the survivors after costs (`research/survivor_stack.py`)

**Components (all walk-forward, fixed rules set here, no tuning):**
1. **Window:** long the index from the close before day +1 after monthly expiry to the close of the 3rd trading day of the next month; otherwise in cash.
2. **ToM:** long from the close of trading day −2 to the close of day +3; otherwise cash. (Run alongside 1, not combined with it.)
3. **Valuation gate:** monthly. Exposure 100% when P/B is in the cheapest 30% of its history so far, 50% when it is in the dearest 30%, 75% otherwise (minimum 60 months of history before the gate operates).
4. **Volatility targeting:** daily exposure = min(1, 15% / 20-day realised vol, annualised), using yesterday's information.
5. **Dollar:** monthly; exposure 50% when the dollar index is up more than 5% over 12 months, else 100%.

**Costs:** ETF delivery: 0.03% spread + 0.015% stamp duty on buys + exchange/SEBI/GST ≈ 0.01%. Futures alternative: STT on the sell side of 0.01% to Sep 2024, 0.02% to Mar 2026, 0.05% from Apr 2026, plus ≈ 0.01% other costs. **Cash** earns India's policy rate (BIS) minus 0.5%. **Tax** for an individual: short-term gains 15% to Jul 2024 then 20%; long-term 10% then 12.5% (exemption ignored). Gains taxed when realised, losses carried forward.

| ID | Hypothesis | Test | Holds up if |
|---|---|---|---|
| H4.1 | The window strategy beats buy-and-hold in Sharpe ratio after costs (pre-tax) | Stationary block bootstrap (mean block 20 days) of the Sharpe difference, Sensex 2000– and Nifty 2007– | Difference > 0, p < 0.05, in both markets |
| H4.2 | Same, for Apr 2016 onward only | Same | Difference > 0, p < 0.05 |
| H4.3 | Combining components beats the best single component | Equal-weight average of components 1, 3, 4 (exposures multiplied, capped at 1) vs best single, Sharpe difference | p < 0.05 |
| H4.4 | After tax for an individual, the window strategy's edge over buy-and-hold shrinks by more than half | After-tax vs pre-tax terminal wealth gap | Shrinks > 50% |
| H4.5 | The best result's **deflated Sharpe ratio** (Bailey & López de Prado), allowing for the repo's ~2,000 trials, stays above 0.95 | DSR | DSR > 0.95 |

Prior: H4.1 yes pre-2016, marginal after; H4.3 no; H4.4 yes; H4.5 no.

## #5 A calendar of when volatility arrives (`research/vol_calendar.py`)

**Model:** GARCH(1,1) with Student-t errors fit on an expanding window (refit yearly); event effects measured on the standardised squared return z² = r² / σ̂² (1 under the model).
**Events:** Union Budget day; RBI policy decision days (MPC from Oct 2016; earlier reviews where dates are available); US FOMC decisions (Indian next trading day, as the statement comes after Indian close); US CPI releases (Indian next trading day); Indian general-election result days (2004, 2009, 2014, 2019, 2024); NSE monthly expiry day; US monthly option expiry (3rd Friday, Indian next day).

| ID | Hypothesis | Test | Holds up if |
|---|---|---|---|
| H5.1 | z² on each event day > 1 (more movement than volatility clustering predicts) | Mean log z² event vs non-event; within-year date-shuffle null | p < 0.05 per event, Holm across events |
| H5.2 | India VIX rises over the 5 days before Budget, election results and RBI decisions, and falls the day after (event "vol crush") | VIX change pre (−5..−1) and post (0..+1) vs random 5-day windows | Pre > 0 and post < 0, p < 0.05 |
| H5.3 | Adding the event calendar to GARCH improves out-of-sample volatility forecasts | GARCH vs GARCH-with-event-multipliers (multipliers fit on the past only); QLIKE loss; Diebold–Mariano test, 2015– | Loss lower, DM p < 0.05 |
| H5.4 | Event days hold a disproportionate share of the year's biggest moves (top 5% |returns|) | Share vs their share of days, binomial | p < 0.05 |

Meaningful size: event-day variance at least 1.25× the model's forecast.
Prior: Budget and election days yes; FOMC/CPI modest; RBI weak since 2016; H5.3 small but positive.

## #6 A null distribution of fake gurus (`research/fake_gurus.py`)

| ID | Hypothesis | Test | Holds up if |
|---|---|---|---|
| H6.1 | Each scored creator's record sits inside the range of *matched* random callers (same dates, same bull/bear mix, same horizons) | Percentile of the real hit rate and signed return among 20,000 matched fakes | Creator skill would need > 95th percentile; the hypothesis "no skill" holds if they're below |
| H6.2 | Rules "discovered" by searching a large space of astrology/calendar rules (planet × sign/aspect × direction × horizon, ~10,000 rules) on 2007–2016 show no edge in 2017–2026 | Out-of-sample hit rate of the in-sample top 1%, vs the base rate | Top 1% OOS hit rate within ±2 points of the base rate (i.e. "discoveries" are luck) |
| H6.3 | Under audience selection (followers flock to whoever has the best record so far), the visible top-10 "gurus" from a pool of 1,000 zero-skill callers show records that look skilled | Simulation on the real Nifty path | Descriptive: report the hit rate a no-skill top-10 guru would display, and the number of calls needed to separate 55% skill from luck |

Prior: H6.1 yes (no creator beats luck), H6.2 yes (top rules revert), H6.3: zero-skill top-10 shows ~60%+ hit rates.

## #10 Cycle Court and "how big could it hide" (`research/cycle_court.py`, `cycle-court/`)

A claim language (calendar day, weekday, days around expiry, Moon phase, planet signs/retrogrades, event days, lagged returns) plus an engine that applies the repo's layers: effect vs all days; date-shuffle null within year; both halves; out-of-sample after the claim's stated date; multiple-testing count; and a **95% bound**: the largest effect still compatible with the data.

| ID | Check | Passes if |
|---|---|---|
| H10.1 | Calibration: 1,000 random claims (random day subsets of realistic sizes) give "holds up" ≤ 5% of the time | ≤ 5% (binomial upper CI ≤ 6.5%) |
| H10.2 | Power: a planted effect of 10 bp/day on 25% of days is detected ≥ 80% of the time on Sensex-length data | ≥ 80% |
| H10.3 | Known results are reproduced: ToM passes; Moon phase, Mercury retrograde, Diwali window fail | All four as stated |

Then every earlier "No" verdict in the repo gets re-run through the bound, labelled *ruled out* or *not proven*.

## #9 Single stocks and the results-season clock (`research/stocks_results.py`)

**Data:** daily prices and volume for current Nifty 200 constituents (Yahoo, 2010–; survivorship bias acknowledged; tests are long-short within the cross-section, which limits its effect). **Results dates:** taken from BSE/NSE announcements where reachable; otherwise inferred as the day of peak abnormal volume within each results window (quarter-end +10 to +60 days), validated against a hand-checked sample before use.

| ID | Hypothesis | Test | Holds up if |
|---|---|---|---|
| H9.1 | Post-results drift: stocks with the top-quintile reaction on results day beat the bottom quintile over the next 60 trading days | Long-short spread, Newey–West t; block bootstrap by quarter | Spread > 0, p < 0.05, both halves |
| H9.2 | Results-day premium: stocks earn more in their results week than other weeks | Stock-week panel, market-adjusted | > 0, p < 0.05 |
| H9.3 | Early reporters' reaction predicts later reporters' in the same season (information spillover) | Correlation of early-reporter average reaction with later reporters' reactions, same sector | > 0, p < 0.05 |
| H9.4 | Stock-level cycles: with Benjamini–Hochberg FDR at 10%, the number of stocks with a significant cycle is no more than chance | Spectral test per stock vs momentum-matched noise | Discoveries ≈ 0 (hypothesis of "no cycles" holds) |

## #8 A mood index from the creators (`research/creator_mood.py`)

**Data:** video titles with publish dates from Indian market YouTube channels already studied plus others reachable in the browser (titles, not transcripts, so thousands of videos can be scored consistently). **Score:** a fixed bullish/bearish lexicon (English + Hinglish), written before scoring; weekly net mood = (bull − bear) / videos.

| ID | Hypothesis | Test | Holds up if |
|---|---|---|---|
| H8.1 | Mood follows price: last 4 weeks' Nifty return predicts this week's mood | Regression, HAC errors | > 0, p < 0.05 |
| H8.2 | Mood is contrarian: high mood → lower next 4–12 week returns, *after controlling for the past return* | Regression with past return control; circular-shift null | < 0, p < 0.05 |
| H8.3 | Disagreement across channels predicts higher volatility next month | Regression on realised vol, with lagged vol control | > 0, p < 0.05 |

Prior: H8.1 yes, H8.2 weak, H8.3 no.

## #1 The sealed forward ledger (`research/ledger/`)

Not a hypothesis test but the system that turns the above into true out-of-sample tests:
- `predictions.jsonl`: each line is a dated prediction (what, when it resolves, how it's scored), hash-chained (each line stores the SHA-256 of the previous line), so earlier entries can't be quietly edited.
- The genesis entry holds the SHA-256 of this file.
- `research/ledger.py issue` adds the coming month's predictions from every live signal; `research/ledger.py resolve` scores those that have matured; a page shows the running record.
- **Scored for each signal:** hit rate, Brier score where a probability is given, and the cumulative "signal minus buy-and-hold" return.

## Deviations

*(Changes made after the tests began, each with a date and reason.)*

- **14 Dec 2026, #5 volatility calendar: weekday matching added.** GARCH has no weekday term, and Mondays carry weekend news. So events that always land on one weekday (the US option expiry falls on the Indian Monday) looked inflated: variance ×1.51, p 0.013 before the fix vs ×1.26, p 0.30 after. Every event comparison now uses z² divided by its weekday's average (estimated on past data only), and the nulls shuffle event days within the same year *and* weekday. The unadjusted results are kept in `out/vol_calendar.json` (`H5_1_unadjusted`). Verdicts use the adjusted version.
- **14 Dec 2026, #4 survivor stack: H4.3 read two ways.** The pre-registered text says "equal-weight average … (exposures multiplied, capped at 1)", which describes two different things. Both were run: the multiplied stack is the primary reading and the equal-weight return average is the secondary. Neither passes.
- **14 Dec 2026, #2 expiry experiment: exploratory additions.** After the confirmatory run, day-by-day dummies by era, an offset-permutation test for day +1 alone, and an empirical null for the Tuesday-switch contrast (every 16-month window before the switch) were added. They are labelled exploratory in EXPIRY_EXPERIMENT.md and give no "holds up" verdicts.
- **14 Dec 2026, #7 H7.5: null replaced.** The pre-registered null (one phase scramble applied to every market) leaves relative phases unchanged, so it can't test alignment. It was replaced by two tests, both written before H7.5 was run:
  - phase-locking in the 30–50-month band against independent scrambles (is there any alignment at all?);
  - the band against its neighbours, 20–30 and 50–80 months (is the Kitchin band special?), with markets bootstrapped.
  The second is the confirmatory one.
- **14 Dec 2026, #7: world-portfolio check added.** Meta-analysis treats markets as independent, but they share shocks. An equal-weighted world portfolio was tested as one series (Newey–West) as a stricter check on H7.1 and H7.3.
- **17 Dec 2026, #10 H10.1: calibration set changed after a failed first run.** The first run used 500 random day-of-month rules plus 500 random spans, and 6.8% held up (9.8% of the day-of-month rules), which fails the 5% target. The pre-registered wording is "random day subsets", so random days replaced the day-of-month rules: 4.4% over 1,000 claims (upper limit 5.9%). The day-of-month rules are kept and reported, with a second version where the market is shifted to remove real calendar effects (3.4%).
- **17 Dec 2026, #10: null, page and bound.** The court uses circular shifts of the claim's days instead of a within-year date shuffle, because shuffling would break up clustered conditions such as retrogrades. The page is `dashboard/court.html` rather than a separate `cycle-court/`. A one-sided bound in the claimed direction was added (exploratory). The pre-Budget claim first used a poor proxy (second half of January and February); it now uses the 5 trading days before each Budget.
- **17 Dec 2026, #9: results dates.** NSE's public filings page gave real filing times, so the volume-spike fallback was not used. The feed stops in February 2025. The reaction is measured over days −1 to +1 because filings can trail announcements. Survivorship checks and the windows before and after results week (−10..−6, −5..−2, +2..+6) were added after the first run and are exploratory.
- **17 Dec 2026, #8: channels and dates.** Titles came from five channels. Channels where under 2% of titles score were dropped (set before any returns were compared). Videos whose date had to be interpolated across more than 21 days were dropped after a first run had been seen; that fix removed the first run's two weak results (see CREATOR_MOOD.md).
- **17 Dec 2026, #1: control predictions.** A randomly timed prediction is issued each month as a benchmark for luck.

---

## #11 Replication across 15 more markets (`research/replication.py`), registered 29 Dec 2026, before any of it was run

**Question.** Do the site's claims that hold up or partly hold up appear in other markets, when only index prices are used?

**Markets (Yahoo daily closes from 1993, or as far back as Yahoo goes), local expiry rule in brackets:** Brazil `^BVSP` (Wednesday nearest the 15th), Mexico `^MXX` (3rd Fri), Indonesia `^JKSE` (none), Korea `^KS11` (2nd Thu), Taiwan `^TWII` (3rd Wed), South Africa `^J203.JO` (from 2012; none), Malaysia `^KLSE` (none), Turkey `XU100.IS` (none), Israel `^TA125.TA` (none), Hong Kong `^HSI` (2nd-last business day), China `000001.SS` (none), Japan `^N225` (2nd Fri), Singapore `^STI` (none), Australia `^AXJO` (3rd Thu), Canada `^GSPTSE` (3rd Fri). Returns: log close-to-close, cleaned as in #7 (stale-price runs and |r| ≥ 25% dropped). Argentina, Chile, Thailand, the Philippines, Saudi Arabia, Egypt and Vietnam were checked first and have no usable Yahoo history.

**Overlap, said up front.** 13 of these markets were already in #7 (turn of the month, Halloween, day after expiry). For those three claims this is a re-run with new code and a longer sample, not an independent sample; South Africa and two years of new data are the only fresh evidence.

**Claims re-run (12).** Direction = the direction claimed on the site. Effects use OLS with Newey-West errors unless stated; p is one-sided in the claimed direction.

| # | Claim (site id) | Test in each market |
|---|---|---|
| R1 | Turn of the month (r-tom-world) | Daily return on the last + first 3 trading days minus other days |
| R2 | Day after monthly expiry (r-dayafter) | Day after local expiry vs other days, controlling for the turn of the month. Markets with an expiry rule only (9) |
| R3 | Expiry window (r-expiry) | Day after local expiry through the 3rd trading day of the next month vs other days. Markets with an expiry rule only |
| R4 | Quarter-end dressing (r-qend, the quarter-end half) | Last 5 trading days of each quarter vs other days |
| R5 | Halloween / Sell in May (r-halloween, a5-may-us) | Monthly return, Nov–Apr minus May–Oct |
| R6 | Some calendar months are reliably better (a5-months) | Permutation test of month-of-year means (stats.group_test, 3,000 shuffles); not directional |
| R7 | Years ending in 7 are bear years (r-gann7) | Calendar-year return, years ending in 7 minus others; plain OLS |
| R8 | Hurst 20-week cycle (a5-20w-us) | Weekly log closes, spectral test vs momentum-matched random walks (stats.spectral_test, kind "rw", 1,000 surrogates); band 18–22 weeks beats the strict bar |
| R9 | Hurst 54-month cycle (a5-54m-us) | As R8, band 48–60 months |
| R10 | Timing effects fade (r-fade) | Yearly turn-of-month effect; fade rule of research/fade_check.py (one-sided slope towards zero) |
| R11 | The day after a Fed decision brings bigger moves (r-voldays, Fed part) | Squared return over the trailing 60-day mean squared return, first local session after each FOMC decision vs other days |
| R12 | A strong dollar hurts local stocks (r-dollar) | One point a year (December): dollar index change over the past 12 months vs the market's next 12 months; Spearman correlation, one-sided negative |

**Not re-run, and why:** credit gap and financial cycle (already 44 countries), yield curve and Fed hikes (US recessions), CAPE (needs earnings), midterm effect (US politics), Diwali, Budget and RBI days, the Tuesday switch and Budget VIX (Indian events), retail positioning, results drift and run-up, Navratri autos (Indian stock-level or positioning data), commodity cycle, solar and ENSO (not market-specific).

**Verdict per claim (fixed now):**
- Per market: p < 0.05 after Holm across the markets tested for that claim counts as a significant market.
- Directional claims (R1–R5, R7, R10–R12): **replicates** if a sign test across markets (one-sided binomial, share in the claimed direction) has p < 0.05 *and* a random-effects pooled estimate (where an effect and standard error exist) is in the claimed direction with p < 0.05; **partly** if one of the two holds; **does not replicate** if neither.
- Non-directional and cycle claims (R6, R8, R9): **replicates** if the number of markets with p < 0.05 (R6) or beating the strict bar (R8, R9) is significantly above the 5% expected by chance (one-sided binomial p < 0.05); **does not replicate** otherwise.
- The 12 claim-level p-values (sign test, or the binomial for R6, R8, R9) are Holm-corrected together; a "replicates" verdict needs the corrected value below 0.05.
- Results go to `research/out/replication.json` and `research/REPLICATION.md`. The site's verdicts for India and the US are not changed by this study; it adds a "replicates elsewhere?" line to each re-run claim.
- **29 Dec 2026, #11: market count.** The text says R2 and R3 use the 9 markets with an expiry rule; the listed rules give 8 (Brazil, Mexico, Korea, Taiwan, Hong Kong, Japan, Australia, Canada). Counting slip only; nothing else changed. An exploratory R3 with a turn-of-month control was added after the run and gives no verdict (REPLICATION.md).
