# Nifty Horizons

A standalone dashboard looking at the Nifty 50 through a broad lens: how weeks, months, quarters, half-years and years relate to each other, and what holding for longer does to the odds. Results with no pattern sit behind a toggle.

```bash
.venv/bin/python research/broad_lens.py                 # -> research/out/broad_lens.json (seconds)
.venv/bin/python research/build_horizons_dashboard.py   # -> nifty-horizons/data.js
python3 -m http.server 8793 --directory nifty-horizons
```

## Findings (NSE data, Jul 1990 – Nov 2026)

- **Holding time is the edge.** The share of month-end starts that ended up was:

  | Hold | Ended up |
  |---|---|
  | 1 month | 57% |
  | 1 year | 70% |
  | 3 years | 87% |
  | 5 years | 94% |
  | 10 years | 99% |

  The median stays around 11–12% a year at every horizon; only the spread narrows.
- **Consistent near miss: big 12-month rallies are partly given back.**
  - After the best fifth of 12-month runs, the next 12 months averaged −1%.
  - After the worst fifth, they averaged +21%.
  - Both eras agree, but it doesn't quite pass correction (adjusted p ≈ 0.06), and it's probably the valuation effect seen through prices.
- **No memory between periods.** No lag at any scale, no pair of months or quarters, and no first-half/second-half link passes. The apparent long-horizon reversal in the lookback × horizon map is mostly an artefact of overlapping windows.

**Method:** every statistic is compared with 2,000 shuffles of the same returns, so the overlap between windows is part of the null. Lags and pairs are corrected together, and every result is checked in 1990–2007 and 2008–2026.

Research tool, not trading advice.
