# Are the cycle tests too strict? A relaxed, multi-method rerun

*Run 5 Dec 2026. Code: [`cycle_strength.py`](cycle_strength.py) (scan, calibration, strictness ladder), [`effect_leaderboard.py`](effect_leaderboard.py) (every test in the repo, uncorrected). Raw numbers: `out/cycle_strength.json`, `out/effect_leaderboard.json`.*

## The question

The repo judges a cycle with five layers of strictness. Was that throwing away real cycles?

| Layer | What it asks | How strict |
|---|---|---|
| 1. Noise model | Is the cycle stronger than a random walk that keeps the market's momentum? | Fair: markets do have momentum |
| 2. Strict bar | Does it beat the *best* random peak at *any* period, not just noise at its own period? | **Very strict**: usually needs 2.2–2.8× the per-period noise level |
| 3. Multiple testing | Does it survive correction for all the tests run? | Strict |
| 4. Both halves | Does it show in both halves of the data? | Moderate |
| 5. Out of sample | Does a cycle fitted on the past predict the future? | The real-world test |

## What was done

1. **Everything relaxed.** The noise model was a plain random walk (returns shuffled, no momentum), the most lenient sensible choice. Each period was judged only against noise at that same period, periods went up to half the sample, and nothing was corrected.
2. **Five methods**, so an artefact of one method can't pass alone:
   - the periodogram (the repo's usual method)
   - a Morlet wavelet, which copes with cycles that drift
   - phase consistency (Bartels-style: do the cycle's phases line up in 4 separate blocks?)
   - autocorrelation at the cycle's lag
   - trough spacing (Hurst-style: how regular are the gaps between lows?)
3. **Five series:**
   - Sensex weekly (1997–)
   - Nifty weekly (2007–)
   - S&P 500 weekly (1950–)
   - US real stocks monthly (1871–2023)
   - gold weekly (2000–)
4. **Consensus:** periods that came up in several methods and markets (within ±20%) were grouped and ranked by how widely they agree.
5. **Calibration, the key step:** the whole relaxed scan was rerun 10 times on fake markets made by shuffling each series' returns, to see how much "agreement" pure luck produces.
6. **Strictness ladder:** the top candidates were put back through the layers one at a time.
7. **Leaderboard:** every p-value in the repo's results (1,990 tests) was ranked with no correction at all.

## Result 1: the most powerful cycle under relaxed rules is about 3.4 years

| Rank | Cycle | Where it shows | Methods agreeing |
|---|---|---|---|
| **1** | **~3.4 years (about 40 months; the "Kitchin" length)** | S&P 500 (3.5y), Sensex (3.4–3.7y), US 1871– (3.1–3.3y), gold (2.8y) | periodogram, wavelet, phase consistency (each p 0.007–0.036 on its own) |
| 2 | ~2.2 years | S&P 500, Sensex, US 1871– | periodogram, wavelet, phase consistency |
| 3 | ~14 weeks | Nifty, gold | wavelet, autocorrelation, trough spacing, phase consistency |
| 4 | ~10 weeks | Nifty, gold | three methods |
| 5 | ~20 weeks (Hurst's "20-week") | S&P 500, gold | three methods |

The ~3.4-year cycle is the one most worth a closer look. It's the only one that appears in all three stock series with the same length, and it has an economic story: the US inventory and business cycle, and the "4-year cycle" that Cowen and Raoul Pal talk about.

**Strength of the 3.4-year cycle when power is averaged across ±20% of the period** (so the exact best period isn't cherry-picked):

| Series | Power vs noise | p (shuffled noise) | p (momentum noise) | First half / second half | Out of sample: direction right (always-up) |
|---|---|---|---|---|---|
| Sensex | 2.6–2.8× | 0.052 | 0.070 | p 0.48 / 0.34 | 51% (68%) |
| S&P 500 | 1.8–2.1× | 0.090 | 0.064 | p 0.02 / 0.10 | 43% (69%) |
| US real stocks 1871– | 2.1–3.6× | 0.002 | 0.014 | p 0.10 / 0.25 | 52% (60%) |
| Gold | 0.35× | 0.89 | 0.89 | – | – |

## Result 2: calibration says the agreement is what noise produces

| | Real data | Fake markets made from shuffled returns (10 runs) |
|---|---|---|
| Peaks with p < 0.05 (relaxed) | 40 | 28–42 (average 35) |
| Biggest agreement (markets × methods) | 12 | 12–25 |
| Groups found by 3+ methods in 3+ markets | 2 | 1–4 (average 2.3) |

**This is the decisive check.** Scanning 70 periods × 5 methods × 5 series finds about 35 "significant" peaks and two or three cross-market agreements even when there's no cycle at all. The real data produces the same amount. Relaxing the rules surfaces cycles, but no more of them than luck does.

## Result 3: the strictness ladder for the top candidate (3.4 years)

| Layer | Sensex | S&P 500 | US 1871– |
|---|---|---|---|
| Relaxed, own period, shuffled noise | p 0.05–0.08 | p 0.09 (0.01 at its single best period) | **p 0.002–0.007** |
| + momentum noise | p 0.07–0.09 | p 0.06–0.31 | p 0.01–0.04 |
| + strict bar (beat any random peak) | 1.4× vs 2.6× needed: **fails** | 1.8× vs 2.4×: **fails** | 1.4× vs 2.4×: **fails** |
| + both halves | neither half significant | first half only (p 0.02) | neither half |
| + out of sample | 51% right vs 68% always-up: **fails** | 43% vs 69%: **fails** | 52% vs 60%: **fails** |

Long US history shows the 3.4-year bump most clearly. Part of that is the data itself: Shiller's prices are monthly averages, and averaging smooths returns in a way a shuffled-noise null doesn't match. Against momentum noise the US figure drops to p 0.01–0.04.

## Result 4: across the whole repo, relaxed rules do find real signal, but not in cycles

Every p-value in the repo's results, uncorrected (1,990 tests, many overlapping):

| | Count | Expected by luck |
|---|---|---|
| p < 0.05 | 234 | 100 |
| p < 0.01 | 109 | 20 |
| p < 0.001 | 21 | 2 |
| Survive a 10% false-discovery rate across all 1,990 | 50 | – |

So there *is* more signal than chance. But it isn't in time cycles. The strongest items are:

| Strongest relaxed results | What they are |
|---|---|
| Daily momentum in Bank Nifty and IT relative to the Nifty; daily Nifty autocorrelation | Short-term momentum (1 day) |
| **Day after F&O expiry → month start**; turn of the month | **Money-flow calendar** (the repo's strongest timing result) |
| El Niño → drought; drought → farm output | Physical and economic chain (not stocks) |
| Inverted yield curve → recession | Credit mechanism |
| Dividend yield and P/B → next 3–5 years | Valuation |
| Monday volatility, budget-week and March/April volatility | Volatility around scheduled news (direction doesn't repeat) |
| April vs March in smaller stocks | Fiscal-year-end selling, episodic |
| Rahu in Dhanishta nakshatra | **Artifact:** one episode (2008) in Indian data, repeated across horizons and sectors |

The dashboard's cycle strengths, relaxed to "beats noise at its own period" (strength > 1) instead of the strict bar:

| Cycle | Strength | Relaxed | Strict bar |
|---|---|---|---|
| Solar cycle (~11y) | 10.3 | yes | **yes** |
| El Niño / La Niña (2–7y) | 9.2 | yes | **yes** |
| Hurst 20-week, S&P 500 | 2.2 | yes | no (2.9 needed) |
| BIS financial cycle (15–20y, credit) | 1.6 | yes | no (2.4) |
| Commodity cycle (3–7y) | 1.1 | yes | no (2.6) |
| Hurst 54-month, S&P 500 | 1.0 | just | no (2.9) |
| Kitchin, Juglar, Kuznets (industrial output); Hurst cycles on the Nifty; 18-year property; 50-year war waves | 0.1–0.95 | no | no |

Relaxed, five more cycles pass. The S&P 20-week and 54-month (about 4.5 years, close to the 3.4–4-year band above) are the most interesting, but the calibration shows a scan of this size throws up a handful of such passes from noise alone.

## Answer

- **We weren't throwing away a strong cycle.** Relaxed as far as it sensibly goes, and checked five ways, the strongest market cycle is a ~3.4-year (Kitchin-length) rhythm. It's about 2–3× noise in three stock series, but:
  - each one is only marginal (p 0.01–0.09)
  - the same amount of agreement appears in shuffled fake markets
  - it fails the strict bar, both-halves and out-of-sample checks everywhere
- **Treat it as a context hint, not a timing tool.** "Markets have had loose 3–4-year swings, roughly in step with the business cycle" is fair to say. "The next low is due in month X" is not.
- **The strict bar is the layer that matters.** It's what separates the Sun and El Niño (10× and 9× noise, real physical cycles) from market cycles (1–3× noise, what scanning noise gives). Easing it would let in about 35 noise peaks per scan along with the one weak real one.
- **Where the extra signal really is:** relaxing finds 5× more p < 0.01 results than luck across the repo. They sit in flows (expiry and month-end), valuation, credit (the yield curve), momentum and scheduled-news volatility, all mechanisms rather than clocks. That's where further work should go.

## Caveats

- **Tests overlap**, since the same effect appears at several horizons and in several sectors. So the leaderboard's excess over luck overstates the number of *independent* findings.
- **10 calibration runs** give a rough range, not a precise null. More runs would tighten it but wouldn't change the conclusion: the real data sits in the middle of the fake-market range on every measure.
- **The phase-consistency method needs at least 1.5 cycles per block**, so it can't see cycles longer than about a sixth of the sample. The trough-spacing method depends on its window rule.
- **Shiller's monthly averages** create a smoothing artifact that the shuffled-noise null doesn't account for. The momentum-noise results are the fairer ones for that series.
