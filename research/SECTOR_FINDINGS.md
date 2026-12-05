# Does the Nifty hide sector patterns? The repo's research rerun on five sector indices

*Run 5 Dec 2026. Code: [`sector_deep.py`](sector_deep.py). Every test with its p-value: [`out/sector_tests.csv`](out/sector_tests.csv). Full output: [`out/sector_deep.json`](out/sector_deep.json).*

**The idea:** the Nifty is a blend of sectors, so a pattern specific to banks or IT could cancel out in the index and be missed. To check, the repo's main tests were rerun on the five largest sector groups. Each sector was tested twice:
- **absolute:** the sector index itself
- **relative to the Nifty:** sector ÷ Nifty, which strips out the market-wide move and leaves only what is specific to that sector

| Sector | Index (Yahoo) | Data |
|---|---|---|
| Banks / financials | Bank Nifty (^NSEBANK) | Sep 2007 – Dec 2026 |
| IT | Nifty IT (^CNXIT) | Sep 2007 – Dec 2026 |
| Oil, gas, power | Nifty Energy (^CNXENERGY) | Jan 2011 – Dec 2026 |
| FMCG | Nifty FMCG (^CNXFMCG) | Jan 2011 – Dec 2026 |
| Autos | Nifty Auto (^CNXAUTO) | Jul 2011 – Dec 2026 |

Tests rerun, using the same code and nulls as the Nifty work:
- **Price patterns:** autocorrelation, trend filter, 200-day average.
- **Calendar:** day of week, month of year, Sell in May, turn of month, Diwali.
- **Cycles:** Hurst cycles, volatility cycles, regular lows.
- **Gann:** all five tests.
- **Planetary:** 24 tests plus turning points.
- **Creator ideas:** RSI regimes, volatility squeeze, analogs.
- **Astrology:** Moon nakshatra, Bayer's Venus rule, the 13 slow-planet rules, and Armstrong's turn dates.
- **New, only possible with several sectors:** sector rotation (do last period's leaders keep leading?) and out-of-sample sector seasonality.

## The short version

**No: the sectors don't hide patterns the Nifty misses.**

| | Count |
|---|---|
| Tests run | 522 |
| p < 0.05 | 40 (26 expected by luck alone) |
| p < 0.01 | 8 (5 expected) |
| Survive a correction for testing 522 things (Holm, or false-discovery rate 10%) | **5** |

The 5 survivors:
- **2 are one-episode artifacts.** "Rahu in Dhanishta nakshatra" on Bank Nifty and Nifty IT. These are the only two sectors with 2008 in their data, and 2008 is that rule's only episode since 2007. The 155-year US test already showed it does nothing ([ASTRO_LONG.md](ASTRO_LONG.md)).
- **3 are day-to-day momentum.** Today's move slightly predicts tomorrow's (autocorrelation about 0.09–0.10). This is the known short-term momentum the Nifty also has, and it's a 1-day effect, too short to use.

The tests on **sector-specific moves** (relative to the Nifty) found almost nothing: 3 of 59 below 0.05, which is what luck gives. That is the direct test of the idea, and it comes back negative. Whatever is specific to a sector has no calendar rhythm, cycle or momentum pattern that the data can find.

## What the sector view does tell us

1. **The turn-of-month effect is market-wide, which supports the money-flow explanation.** Bank, IT, Energy and Auto each show the turn-of-month gain (p 0.01–0.03), the Nifty's one real calendar effect. In every case it **disappears in the relative series**. If month-end salaries, SIPs and fund inflows drive it, it should lift all sectors together and leave no sector-specific trace, and that's what the data shows. FMCG, the lowest-beta sector, shows none.
2. **No sector rotation.** Ranking the five sectors by their past 1, 3, 6 or 12 months and holding the leader over the laggard did *not* pay: −6.4% to −0.1% a year, with the leader beating the laggard in only 50–52% of months (p 0.50–0.86). Cross-industry momentum is a known effect in big markets with many industries; with five Indian sectors over 15 years it isn't there.
3. **No sector seasonality that survives out of sample.** I picked each sector's best and worst 3 months from the first half of its data and tested them on the second half.

   | Sector | Best months chosen | Worst months chosen | 2nd half: best minus worst | p |
   |---|---|---|---|---|
   | IT | Jul, Feb, Aug | Apr, Mar, Sep | +2.1%/month | 0.09 |
   | FMCG | May, Aug, Apr | Jan, Oct, Sep | +0.9% | 0.21 |
   | Bank | Oct, Sep, Apr | Feb, Jun, Aug | +0.5% | 0.33 |
   | Energy | Oct, Aug, Apr | Mar, Nov, May | +0.0% | 0.49 |
   | Auto | Sep, Aug, Apr | Jan, May, Jun | −0.9% | 0.74 |
   | Pooled | | | +0.5% | 0.18 |

   IT's results-season months come closest, but don't clear the bar. "Festive-season" months for FMCG and Auto show no lasting edge.
4. **Defensive and growth sectors behave differently, but not reliably.**
   - FMCG did *better* when below its 200-day average: 25% a year vs 5% above it (p 0.01), in both halves (57% vs 6%, then 11% vs 4%). That fits a defensive sector that gets bought on dips. But it's 1 of 522 tests, it doesn't survive correction, and FMCG is rarely below its average.
   - IT did better above its average (16% vs 2% a year), but that isn't significant (p 0.31).

   Treat both as descriptions of each sector's character, not as signals.
5. **Gann, Hurst, planetary and creator rules fail on sectors just as on the Nifty.** The scattered hits look like noise: Saturn's sidereal sign and volatility for Bank and IT, the Jupiter–Saturn angle for IT and FMCG, Moon nakshatra for Auto, and RSI "value buy" for Bank. They are spread across sectors with no shared pattern, about as many as chance predicts, and slow-planet labels over 15 years mostly pick out calm or stormy eras. Bank's RSI value-buy edge (p 0.008) repeats the Nifty result on the same handful of episodes.

## Why the idea doesn't work out (and what would)

- Sector-specific moves are driven by news specific to each sector (earnings, regulation, commodity prices, the rupee for IT). That is exactly what a calendar or planetary clock can't see. Splitting the index removes the shared market noise but leaves this sector noise, which is larger.
- Fifteen to nineteen years of sector data and 5× more tests make luck *more* likely, not less. Testing 522 things produced 40 "hits", 26 of which were expected anyway.
- What *could* work at the sector level is what works at the index level: valuation. Sector P/E and P/B from niftyindices.com, run through the repo's valuation gate, would test whether a cheap sector beats an expensive one over the next 1–3 years. That data isn't in this checkout and would need the same browser download used for the Nifty.

## Caveats

- Yahoo's sector indices start in 2007 or 2011, so these tests have half the history of the 1990–2026 Nifty work. Era splits are at each sector's midpoint.
- Bank Nifty stands in for financial services; Nifty Financial Services only starts in 2011.
- The Hurst and volatility-cycle tests report pass or fail against a 95% noise bar; their p-values are coded as 0.04 for a pass and 0.5 for a fail in the grid. 2 of the 35 cycle tests passed, about what luck gives (1.75). One is a volatility cycle in FMCG. The other is Energy's 40-week Hurst cycle, which only just beats its local bar (1.85 vs 1.82) and fails the strict bar (2.67).
- `nifty_deep.patterns` and `nifty_deep.planets` gained a `split` parameter so their era checks work on shorter series. The default keeps the Nifty results unchanged.
