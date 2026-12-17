# Combining the survivors: does anything beat buy-and-hold after costs and tax?

*Run 14 Dec 2026. Pre-registered as #4 in [PREREGISTRATION.md](PREREGISTRATION.md) (H4.1–H4.5). Code: [`survivor_stack.py`](survivor_stack.py); raw numbers and year-by-year returns: [`out/survivor_stack.json`](out/survivor_stack.json). Sensex Jun 2000 – Dec 2026; Nifty 50 Sep 2007 – Dec 2026. Index returns include dividends; time out of the market earns India's policy rate minus 0.5%; ETF trading costs are charged on every change in exposure.*

## The strategies (fixed in advance, no tuning)

| Strategy | Rule | Time in market |
|---|---|---|
| Hold | always invested | 100% |
| Window | from the close of monthly expiry to the close of the 3rd trading day of the next month | 23% |
| Turn of month | last trading day + first 3 | 20% |
| Valuation gate | 100% / 75% / 50% by Nifty P/B percentile (cheap / middle / dear), monthly | 75% |
| Volatility target | min(1, 15% ÷ 20-day realised volatility) | 84% |
| Dollar | 50% after the dollar index rose more than 5% in a year | 87% |
| Stack | window × valuation × volatility target | 14% |
| Day after expiry (exploratory) | only that one day a month | 5% |

## Results: Sensex 2000–2026

| Strategy | CAGR | Volatility | Sharpe | Worst fall | Costs a year |
|---|---|---|---|---|---|
| Hold | 13.7% | 21.2% | 0.43 | −60% | — |
| **Window** | **14.9%** | 10.2% | **0.82** | −18% | 0.69% |
| Turn of month | 14.6% | 9.4% | 0.86 | −19% | 0.69% |
| Valuation gate | 12.8% | 17.0% | 0.44 | −47% | 0.01% |
| Volatility target | 12.5% | 14.5% | 0.47 | −35% | 0.10% |
| Dollar | 12.2% | 18.7% | 0.39 | −59% | 0.02% |
| Stack | 11.2% | 5.4% | 0.87 | −10% | 0.45% |
| Day after expiry | 8.8% | 5.3% | 0.48 | −13% | 0.69% |

On the Nifty (2007–) the order is the same: hold Sharpe 0.34, window 0.71, stack 0.72.

## Pre-registered tests

| Hypothesis | Result | Verdict |
|---|---|---|
| H4.1 Window beats hold in Sharpe after costs | Sensex +0.39 (p 0.024), Nifty +0.37 (p 0.061); Holm 0.09 and 0.18 | **Partly**: large, but not past correction |
| H4.2 Same, since Apr 2016 | +0.13, p 0.35 | **No**: the edge is mostly from before 2016 (see [EFFECT_LIFECYCLE.md](EFFECT_LIFECYCLE.md)) |
| H4.3 The combination beats the best single strategy | Stack vs window +0.06 (p 0.26); equal-weight average −0.20 | **No**: the stack only lowers risk; it doesn't add return per unit of risk |
| H4.4 After tax, the window's edge over hold shrinks by more than half | Sensex: pre-tax 36× vs 28× → **after tax 18× vs 23×** (edge reversed); Nifty: edge shrinks 94% | **Holds up** |
| H4.5 Deflated Sharpe, allowing for ~2,000 tests in the repo, above 0.95 | Best strategy (stack): 0.84 on the Sensex, 0.37 on the Nifty | **No** |

## Why tax decides it

For an Indian individual, the window strategy turns a long-term gain into twelve short-term gains a year (15%, then 20% from Jul 2024, instead of 10–12.5% once at the end). It also spends 77% of the time in a liquid fund whose interest is taxed at the slab rate (30% assumed). Buy-and-hold defers almost all its tax to the end. Its after-tax wealth lead over the window strategy (23× vs 18× on the Sensex) is wider than any pre-tax edge the timing had.

The strategies are only competitive in a **tax-free wrapper**, such as a fund's own book, a pension account, or an investor taxed only on business income with losses elsewhere. Even then, the edge since 2016 is not statistically distinguishable from zero.

## Bottom line

- The window strategy matches buy-and-hold's return with half its volatility and a third of its worst fall. That is real and worth knowing.
- It does not survive multiple-testing correction, the post-2016 era, or a deflated Sharpe that counts the ~2,000 trials in this repo.
- For a taxed individual it loses outright.
- Combining survivors reduces risk but adds no edge. The components are largely the same bet: the window and turn of month are correlated 0.89.

The practical use is as a **risk dial** (when to add, when to wait), not as a return engine.
