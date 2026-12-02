# Nifty Long Run

A standalone dashboard that asks whether anything known today says something about the Nifty 50 over the next 3 to 5 years. It tests 29 signals:
- 24 wild ideas across ten directions:
  - pattern twins
  - volatility regimes
  - tail echoes
  - market words
  - cycles
  - how the last stretch was made
  - market time
  - fractal echo
  - overnight vs daytime
  - anchors
- a visibility graph and a wider net:
  - election cycle
  - Jupiter–Saturn
  - the 18.6-year lunar node
  - sunspots
- valuation, for reference.

```bash
.venv/bin/python research/fetch_nifty_ohlc.py        # Yahoo opens, for the overnight split (once)
.venv/bin/python research/multi_year.py              # -> research/out/multi_year.json (~2 min)
.venv/bin/python research/build_longrun_dashboard.py # -> nifty-long-run/data.js
python3 -m http.server 8795 --directory nifty-long-run
```

It also needs:
- `data/ephemeris_daily.csv` (from `research/ephemeris.py`)
- `data/external/sunspots_monthly.csv`, the SILSO monthly total sunspot number from https://www.sidc.be/SILSO/INFO/snmtotcsv.php

## Findings (data to 27 Nov 2026)

- **Only valuation works.** Dividend yield and P/B pass correction and keep their sign in both halves of the start dates. They are weaker in the second half, after Jun 2010.
- **The valuation gate** is walk-forward, with no hindsight. Each month, yield and P/B are ranked against their own past.
  - **Green** (cheapest 30%): next 3 years median +20.6% a year, every start ended up, worst +12.0% a year.
  - **Red** (dearest 30%): +8.4% a year over the next 3 years, and 9% of starts lost money.
  - **Now: neutral.** The gate was green from May to Oct 2026; November's rally moved it back to neutral.
- **Mean reversion is partly arithmetic.** The 10-year return and the distance from the 5-year average look like strong reversal signals. But random paths with no memory produce about half the effect, and what's left is within chance.
- **None of the 24 wild ideas survives.**

## Method

Each signal is scored by its rank correlation with the next 36- and 60-month return, averaged.
- **Price-based signals** are recomputed on 500 random price paths made from one-year blocks of real daily moves.
- **Other signals** are compared with 2,000 IAAFT surrogates, which keep each signal's own slow rhythm.
- **Every signal** must also pass a circular-shift check.

Holm correction is applied across the 24 wild signals. With 5-year windows there are only about 7 separate periods (under 5 for valuation, which starts in 1999). The choice of yield and P/B for the gate used the full history.

Research tool, not trading advice.
