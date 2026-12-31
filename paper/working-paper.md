# Time cycles under test: what survives fair nulls, pre-registration and tax in Indian and global markets

*Working paper. Draft, not submitted. Author: [to be added by the owner]. Every table and number marked as generated comes from `paper/build.py` reading the repository's results; nothing in those blocks is typed by hand.*

## Abstract

Claims that markets, economies and history move in regular cycles are popular with investors and widely sold. We test 100 of them, from Kitchin, Juglar and Kondratiev waves to Hurst price cycles, Gann dates, astrology, calendar effects and positioning signals. The tests use one framework: spectral tests against noise with the same structure as the data, a family-wise "strict bar" for searching many cycle lengths at once, Holm correction within families, and pre-registration before data are touched. Natural cycles (the solar cycle, ENSO), the yield curve as a US recession warning, valuation as a guide to 10-year returns, and the predictable timing of volatility around scheduled events survive. Almost every price cycle and timing rule does not.

Of the calendar effects that survive in India, we find three things:

- they fade at about 0.2 standard deviations per decade;
- their broad forms (turn of the month, Halloween, quarter-end strength) replicate across 15 other markets, while India's expiry-specific effect does not;
- after Indian short-term capital gains tax, a strategy built on the strongest of them ends level with buying and holding.

Two forecasters with enough dated public calls to judge show no skill against an always-long baseline. Predictions are now issued in advance on a hash-chained, publicly timestamped ledger.

<!-- BEGIN:tally -->
100 claims: 9 hold up, 21 partly hold, 62 do not, and 8 cannot be tested (too few repeats).
<!-- END:tally -->

## 1. Introduction

Cycle claims share a structure that makes them hard to refute and easy to believe. A chart shows a few evenly spaced lows; the eye extends the pattern; the next low is projected. But a random walk produces evenly spaced-looking lows too, and anyone who searches many cycle lengths will find one that fits the past. The questions are whether a claimed rhythm is stronger than chance at its own length, and whether it is still stronger once the search over lengths, markets and rules is accounted for.

We built a public test bench for these claims (the Time Cycles site) and applied the same rules to every claim:

- a null that keeps the data's structure;
- correction for the number of things tried;
- an out-of-sample or forward check where possible;
- for anything an investor might act on, costs and tax.

This paper reports what survives.

## 2. Data

- **Indian markets:** Nifty 50 daily closes from Yahoo Finance (September 2007 on), the Sensex from July 1997, and monthly Nifty level, P/E, P/B and dividend yield from 1990 (originally NSE).
- **Other markets:** Yahoo closes for 29 markets for the cross-market work, and the S&P 500 and Shiller's US series from 1871 (shillerdata.com).
- **Economic series:** BIS credit gaps, OECD industrial production (SDMX), NBER dates, World Bank commodity prices, Maddison GDP and MARS war deaths.
- **Natural series:** SILSO sunspots and NOAA ONI and AMO.

Every download is logged with its URL, retrieval time and SHA-256 in a hash-chained provenance file. Each verdict records which input files it came from, and verdicts resting on data more than about 12 months old are flagged.

## 3. Method

**3.1 Cycles: spectral test against matched noise.** For each series we compute the periodogram and compare it with 1,000 surrogate series.

- **Surrogates:** random walks with the same step distribution and momentum for prices; AR(1) red noise or IAAFT surrogates for smooth series.
- **Noise band:** the 95th percentile of surrogate power at each length.
- **Strict bar:** the 95th percentile, across surrogates, of the largest ratio of power to band over all lengths searched. This is a family-wise threshold for having looked at every length.
- **Verdicts:** a cycle *holds up* only above the strict bar. Beating the band alone earns *partly holds*.

The interactive explainer on the site (`noise.html`) runs a miniature of this test in the browser. On pure noise it passes the strict bar about one time in twenty, while noise beats the plain band somewhere about two times in three.

**3.2 Timing and event claims.** Return differences are estimated by OLS with Newey–West errors. Nulls preserve calendar structure: within-year date shuffles, circular shifts or block bootstraps of at least 20 days. Multiple claims in one family are Holm-corrected.

A verdict of *holds up* needs three things:

- corrected p < 0.05;
- the same sign in both halves of the sample;
- an effect large enough to matter, stated in advance.

A failure is reported as *ruled out* only when the 95% interval excludes a meaningful effect; otherwise it is *not proven*.

**3.3 Cycle Court.** A browser tool lets anyone define a set of days and test it against every circular shift of the Sensex calendar. The court reports a pass mark that tightens as the visitor tries more claims. Its calibration was pre-registered:

<!-- BEGIN:court -->
On 500 random day sets the court passed 3.6% as holding up, and on 500 random spans 5.2%. A planted +10 bp/day on a quarter of days was found 84.5% of the time when scattered and 81.0% when clustered. Random day-of-month rules passed 10.4%, falling to 3.4% once the calendar link was broken.
<!-- END:court -->

**3.4 Pre-registration and the forward ledger.** Eleven studies were pre-registered before their data were touched (`research/PREREGISTRATION.md`, sealed by a published hash). Predictions are appended to a hash-chained ledger. A scheduled job grades them with the hash of the price file it used and stamps the chain head into the Bitcoin blockchain through OpenTimestamps. <!-- BEGIN:ledger -->
The ledger holds 10 predictions and 0 graded results, the first entered on 2026-12-17; every line carries the SHA-256 of the line before.
<!-- END:ledger -->

**3.5 Replication.** Twelve claims that hold up or partly hold up and need only index prices were re-run on 15 other markets (pre-registration #11). The verdict rule was fixed before the run:

- a sign test across markets, Holm-corrected across the 12 claims;
- a random-effects pooled estimate in the claimed direction.

**3.6 Fade check.** Every claim that holds up either gets a yearly effect series, tested for a one-sided trend towards zero (Newey–West), or carries a stated reason it cannot fade.

**3.7 Costs and tax.** The surviving signals were combined into a pre-registered strategy, run day by day with dividends, cash yield, trading costs and Indian tax:

- STCG at 15%, then 20% from 23 July 2024, netted by financial year with losses carried forward;
- dividends and interest at a 30% slab;
- 12.5% LTCG at the end for buy-and-hold.

## 4. Results

**Table 1. Verdicts by area.** *(generated)*

<!-- BEGIN:areas -->
| Area | Verdict | Claims | Hold up | Partly | Do not | Untestable |
|---|---|---|---|---|---|---|
| 1. Cycle lab | method | 0 | 0 | 0 | 0 | 0 |
| 2. Economic waves | not supported | 5 | 0 | 0 | 4 | 1 |
| 3. Credit and debt cycles | mixed | 2 | 0 | 2 | 0 | 0 |
| 4. Monetary and liquidity cycles | supported | 9 | 1 | 2 | 4 | 2 |
| 5. Market cycles | mixed | 41 | 5 | 11 | 25 | 0 |
| 6. Sentiment and crowd psychology | supported | 11 | 1 | 1 | 9 | 0 |
| 7. Sectors, commodities and property | not supported | 11 | 0 | 4 | 6 | 1 |
| 8. Demographic and generational cycles | descriptive | 2 | 0 | 0 | 1 | 1 |
| 9. Geopolitics, empires and unrest | not supported | 3 | 0 | 0 | 1 | 2 |
| 10. Natural and astronomical cycles | supported | 16 | 2 | 1 | 12 | 1 |
<!-- END:areas -->

**Table 2. The claims that hold up.** *(generated)*

<!-- BEGIN:supported -->
| Claim | Market | Evidence |
|---|---|---|
| An inverted yield curve warns of recession | US | 8 of 10 inversions were followed by recession within 2 years vs 26% for a random month; median lead 8 months. |
| Most index gains come from the day after monthly F&O expiry to the 3rd trading day of the next month | India | 23% of days earned 88% of Nifty gains since 2007 (+36%/yr inside vs +1.4%/yr outside) and 86% of Sensex gains since 2000. Window beat the rest in 15/20 years; the 5 days after expiry pass Holm on the Sensex (+12 bp/day). Weaker since 2016. |
| Market timing effects fade once they are known | India | Ten Indian effects, 1998–2026: average strength falls 0.22 SD per decade (p 0.002), whichever effect is left out. Day-to-day momentum in the Nifty more than halved. |
| November to April beats May to October worldwide | Global | Positive in all 28 markets outside India, +1.0% a month pooled, in both halves. A world portfolio: +1.2% a month, p 0.01. India: +0.1%. |
| Some days reliably bring bigger moves: Budget, RBI and the day after the Fed | India | Sensex variance against a volatility model: Budget 3.1×, RBI policy 1.3×, day after a Fed decision 1.3× (all p < 0.05 after Holm). RBI days mattered mostly before 2014. Monthly expiry day: no extra. |
| India VIX drops once the Budget is out | India | India VIX fell in 91% of 22 Budgets, by 12.7% on average (p 0.0002). The rise beforehand is unproven (p 0.06). |
| Expensive markets (high CAPE) deliver lower 10-year returns | US | Correlation -0.50 since 1881 (-0.53 using one point per decade). |
| The Sun has an ~11-year cycle | Global | Strength 10.3 vs strict bar 2.7. |
| El Niño / La Niña recur every 2–7 years | Global | Strength 8.30 vs strict bar 2.85. |
<!-- END:supported -->

The pattern is consistent. Natural cycles with physical drivers clear the strict bar easily. Slow valuation and the yield curve carry information over years. In markets, what survives concerns *when risk arrives* (Budget, RBI and Fed days; the fall in India VIX after the Budget), not *which way prices go*. Every Hurst cycle tested on the Nifty and S&P 500 fails out of sample, as do Gann dates, planetary rules, nakshatras, lunar phases and positioning extremes.

**Table 3. Replication in 15 more markets (pre-registered #11).** *(generated)*

<!-- BEGIN:replication -->
| Claim | Verdict | Markets in the claimed direction | Pooled effect (se) | Claim p, Holm |
|---|---|---|---|---|
| R1 Turn of the month | replicates | 15 of 15 | +9.52 (1.42) | 0.00037 |
| R2 Day after monthly expiry | does not replicate | 4 of 8 | -1.31 (2.43) | 1 |
| R3 Expiry window (day after expiry to 3rd trading day) | replicates | 8 of 8 | +5.18 (1.09) | 0.0295 |
| R4 Quarter-end dressing (last 5 days) | replicates | 13 of 15 | +5.47 (1.25) | 0.0295 |
| R5 Halloween: Nov-Apr beats May-Oct | replicates | 15 of 15 | +1.04 (0.15) | 0.00037 |
| R6 Some calendar months are reliably better | does not replicate | 3 of 15 pass | – | 0.181 |
| R7 Years ending in 7 are bear years | does not replicate | 5 of 14 | +5.18 (1.87) | 1 |
| R8 Hurst 20-week cycle | does not replicate | 0 of 15 pass | – | 1 |
| R9 Hurst 54-month cycle | does not replicate | 0 of 15 pass | – | 1 |
| R10 Timing effects fade (turn of the month) | replicates | 14 of 15 | -0.66 (0.10) | 0.00488 |
| R11 The day after a Fed decision brings bigger moves | replicates | 14 of 15 | +0.21 (0.05) | 0.00488 |
| R12 A strong dollar hurts local stocks | replicates | 13 of 15 | -0.16 (0.05) | 0.0295 |
<!-- END:replication -->

The broad calendar effects travel. India's distinctive finding, the strength of the day after monthly F&O expiry, does not: elsewhere that day is ordinary. An exploratory check suggests the "expiry window" replicates mainly because it contains the turn of the month.

**Table 4. Do the surviving effects fade?** *(generated)*

<!-- BEGIN:fade -->
| Claim | Measure | Early half | Late half | Trend p (one-sided) | Verdict |
|---|---|---|---|---|---|
| a5-r-expiry | Sensex, bp/day inside the window minus outside | +25.4 | +8.42 | 0.036 | fading |
| a5-r-halloween | S&P 500, % a month, Nov-Apr minus May-Oct | +1 | +0.555 | 0.035 | fading |
| a5-r-voldays | Sensex, event-day variance over the previous 60 sessions' variance, minus 1 | +0.701 | +0.423 | 0.183 | steady |
| a5-r-volcrush | India VIX, % fall across the Budget (positive = fell) | +19.5 | +11.1 | 0.039 | fading |
| a6-a6-cape | US, correlation of log CAPE with next-10-year real return, per decade of start | -0.554 | -0.657 | 0.746 | steady |

Across ten Indian effects (1998–2026) the pooled strength falls 0.22 SD per decade (95% CI -0.37 to -0.07; one-sided p 0.002).
<!-- END:fade -->

**Table 5. What tax leaves (Nifty 50, survivor study #4).** *(generated)*

<!-- BEGIN:tax -->
| Strategy | Before tax | Hold, before tax | After tax | Hold, after tax | Edge a year before → after tax |
|---|---|---|---|---|---|
| Expiry window | 9.96× | 7.35× | 6.29× | 6.17× | +1.8 → +0.1 pts |
| Turn of the month | 8.00× | 7.35× | 5.21× | 6.17× | +0.5 → -1.0 pts |
| Day after expiry | 4.99× | 7.35× | 3.38× | 6.17× | -2.3 → -3.5 pts |

Nifty 50, 2007-09-18 to 2026-12-11.
<!-- END:tax -->

## 5. Forecasters

We scored every creator with enough dated, public market calls: two YouTube cycle forecasters, an astrologer appearing on business television, and four financial astrologers. The baseline is how often being long would have been right on the same dates, since markets rise more often than they fall. The luck test shuffles the direction of each creator's calls.

**Table 6. Creator track records.** *(generated)*

<!-- BEGIN:creators -->
| Creator | Calls | Graded | Right | Always long | Luck p | Verdict |
|---|---|---|---|---|---|---|
| Sharad Jhunjhunwala (@sharadjhun) | 27 | 27 | 44% | 74% | 0.72 | No skill shown |
| David Hickson (Hurst cycles) | 144 | 142 | 53% | 63% | 0.16 | No skill shown |
| Dr. Jai Madaan (TV and podcast guest) | 17 | 15 | 73% | – | – | Too few calls to judge |
| Four financial astrologers | 4 | 2 | 0% | – | – | Too few calls to judge |
<!-- END:creators -->

Neither forecaster with enough calls to judge beats always-long. The stance data are published in the same schema as a companion repository's creator ledger, so the two can be merged.

## 6. Discussion

Three lessons generalise:

- **The search itself is the main source of false cycles.** A test at one length is not enough; the strict bar, or an equivalent family-wise threshold, is the minimum. About one random day-of-month rule in ten looks good on the Sensex, because the Sensex has real day-of-month structure that arbitrary rules stumble on.
- **What survives a fair test still fades,** consistent with McLean and Pontiff (2016). Old backtests therefore overstate what an investor can expect.
- **For an Indian individual, tax is decisive.** Short-term gains tax on frequent switching takes most of a historical edge. A timing strategy has to beat the index's own return by a wide margin before costs and tax just to finish level. The site's calculator makes that margin explicit for any inputs.

## 7. Limitations

- Yahoo index data exclude dividends and have holiday artefacts; we drop stale runs and extreme prints.
- Cross-market replication overlaps with an earlier 29-market study for three of the claims, so those are not fully independent evidence.
- Creator records cover public, dated calls only; calls made in private channels are missing.
- Several Indian series are short (Nifty daily from 2007).
- The tax model is simplified: costs are not deductible, and surcharge and the eight-year loss carry-forward limit are ignored.
- The forward ledger is young: most of its predictions have not yet resolved.

## 8. Reproducibility

Everything runs from the repository:

- `python run.py` rebuilds every area and its verdicts.
- `research/*.py` runs each study.
- `paper/build.py` fills this paper's tables.
- `pytest` checks every frozen verdict against committed fixture data, offline.

The dashboard, data provenance, ledger and timestamps are public.

## References

*(to be checked against the published versions before submission)*

- Bailey, D. H. and López de Prado, M. (2014). The deflated Sharpe ratio. *Journal of Portfolio Management* 40(5).
- Bouman, S. and Jacobsen, B. (2002). The Halloween indicator, "Sell in May and go away": another puzzle. *American Economic Review* 92(5).
- Campbell, J. Y. and Shiller, R. J. (1998). Valuation ratios and the long-run stock market outlook. *Journal of Portfolio Management* 24(2).
- Estrella, A. and Mishkin, F. S. (1998). Predicting U.S. recessions: financial variables as leading indicators. *Review of Economics and Statistics* 80(1).
- Harvey, C. R., Liu, Y. and Zhu, H. (2016). … and the cross-section of expected returns. *Review of Financial Studies* 29(1).
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6(2).
- Hurst, J. M. (1970). *The Profit Magic of Stock Transaction Timing*. Prentice-Hall.
- Lakonishok, J. and Smidt, S. (1988). Are seasonal anomalies real? A ninety-year perspective. *Review of Financial Studies* 1(4).
- McLean, R. D. and Pontiff, J. (2016). Does academic research destroy stock return predictability? *Journal of Finance* 71(1).
- Newey, W. K. and West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica* 55(3).
- Politis, D. N. and Romano, J. P. (1994). The stationary bootstrap. *Journal of the American Statistical Association* 89(428).
- Schreiber, T. and Schmitz, A. (1996). Improved surrogate data for nonlinearity tests. *Physical Review Letters* 77(4).
