# Ten wild directions, tested

*Run 5 Dec 2026. Directions 1–3 are in [FLOW_CYCLES.md](FLOW_CYCLES.md). Directions 4–10 are here; code: [`wild_ideas.py`](wild_ideas.py), raw numbers: [`out/wild_ideas.json`](out/wild_ideas.json).*

## Scorecard for all ten

| # | Direction | Verdict | Headline |
|---|---|---|---|
| 1 | Forced-flow calendar | **Yes, the strongest timing effect in the repo** | Day after F&O expiry → 3rd trading day of the next month: 23% of days, 86–88% of all gains since 2000/2007 (61–65% since 2016); fading |
| 2 | Monsoon chain | Economic links yes, market link no | El Niño → drought (p 0.0004) → farm output −2.7% vs +4.8%; Sensex after droughts +23% vs +10% (opposite of the claim) |
| 3 | Retail participation waves (Google Trends) | No standalone signal | Searches spike at tops *and* bottoms; adds little beyond the past year's move |
| 4 | Credit and liquidity cycle | Mostly no; one consistent hint | A strong dollar over the past year → weaker Sensex over the next (rank corr −0.26, p 0.046, the same in both halves); India's credit gap, Fed phases and US yields show nothing |
| 5 | Hindu-calendar behaviour | No for the index and gold; a hint for autos | Pitru Paksha shows no weakness; Nifty Auto from Navratri to Dhanteras +2.7% on average, up in 75% of years (p 0.09) |
| 6 | YouTube fear gauge | Couldn't be built properly | YouTube doesn't publish view history. Google Trends "stock market crash" stands in (direction 3): no signal |
| 7 | Global lead-lag | Daily yes (overnight news), monthly no | S&P 500 today → Nifty tomorrow, correlation 0.23; past 1–6 months of the S&P, Hang Seng, crude or dollar → Nifty next month: nothing |
| 8 | Space weather | No | Days after geomagnetic storms: no lower returns on the S&P (1950–), Sensex or Nifty |
| 9 | Cricket and national mood | No | After 12 big-match losses, the Sensex rose the next day on average (+0.17% vs +0.04%) |
| 10 | Machine-found cycles; "Nifty birth chart" | No | Cycles found in the first half and frozen called direction worse than always-long in the second half (44–48% vs 67–70%); birth-chart transits fail |

## 4. Credit and liquidity

Each signal was tested against the Sensex's next 12 months (monthly, Jul 1997 – 2026), using only what was known at the time. The null rotates the signal against the market by at least 3 years.

| Signal | Claim | Rank correlation (p) | Halves |
|---|---|---|---|
| **Dollar index, 12-month change** | strong dollar hurts EM | **−0.26 (0.046)** | −0.22 / −0.22 |
| USD/INR, 12-month change | weak rupee hurts | +0.30 (wrong way) | +0.41 / +0.13 |
| India credit-to-GDP gap (BIS) | high gap, lower returns | +0.11 (0.89); 36 months −0.03 (0.37) | +0.26 / −0.11 |
| India credit growth | fast growth, lower returns | +0.15 (0.94) | +0.44 / −0.21 |
| US 10-year yield, 12-month change | rising yields hurt | +0.03 (0.62) | |
| Fed easing phase | easing helps | +0.02 (0.41) | |

- **The dollar result is the only consistent one.** It goes the claimed way, by the same amount in both halves, and has a mechanism (foreign flows into emerging markets). With six other tests in the family it doesn't survive correction (Holm 0.32), so it's a candidate, not a finding.
- **The rupee goes the opposite way** because the rupee weakens *after* Indian sell-offs, so a weak rupee marks a cheap market.
- **India's credit cycle** has only about 1.5 cycles in this window, and the sign flips between halves. Its known value is as a banking-crisis warning across countries (area 3), not as a market timer.

## 5. Hindu-calendar behaviour

Windows were computed from the ephemeris (new and full moons) and the Diwali dates already in the repo:
- **Pitru Paksha:** the full moon to Mahalaya Amavasya, about 15 days in September/October, when many families avoid new purchases.
- **Navratri to Dhanteras:** Mahalaya to 2 days before Diwali, the festive-buying season.

Each was compared with the same windows placed elsewhere in the same year.

| Asset | Pitru Paksha (claim: weak) | Navratri → Dhanteras (claim: strong) |
|---|---|---|
| Sensex (30 years) | +0.7 bp/day (p 0.55); up in 57% of years | −6.1 bp/day (p 0.85) |
| Nifty (20) | −0.8 (p 0.45) | −5.0 (p 0.78) |
| **Nifty Auto (16)** | −8.8 (p 0.20); window avg −0.6% | **+10.7 (p 0.09); avg +2.7%, up in 75% of years** |
| Gold in rupees (23) | +0.4 (p 0.53) | +0.5 (p 0.46); up in 78% of years, avg +1.2%, but no more than other weeks that year |

- The behaviour is real, as auto sales and gold buying jump in the festive season. But it's known in advance, so the index and gold prices don't move on it.
- Autos are the one place a hint shows: weak in Pitru Paksha, strong into Dhanteras, the right direction for both. That's 16 years and doesn't survive correction (Holm 0.72). It's worth tracking, not acting on.

## 7. Global lead-lag

- **Daily:** today's S&P 500 move correlates 0.23 with the Nifty's next day (4,582 days). That's the US session's news arriving in India overnight. It's tradeable only through GIFT Nifty or at the open, and it's not a cycle. The Hang Seng (0.01), crude (0.05) and the dollar (−0.05) barely register.
- **Monthly:** the S&P 500, Hang Seng, crude or dollar over the past 1, 3 or 6 months says nothing about the Nifty's next month (all |rank corr| < 0.1, all p > 0.14). The reverse, India leading the US, is also nothing.

## 8. Space weather

Geomagnetic storm onsets (Ap ≥ 30, GFZ Potsdam index, 1,494 onsets since 1932) were checked against the next 6 trading days. Krivelyova & Robotti (2003) reported lower returns after storms.

| Market | Excess return in the 6 days after storms | p (lower) | Halves |
|---|---|---|---|
| S&P 500, 1950– | +0.4%/yr | 0.53 | +0.1 / +1.2 |
| Sensex, 1997– | −2.2%/yr | 0.42 | −8.1 / +4.6 |
| Nifty, 2007– | −3.4%/yr | 0.38 | −27 / +16 |

Nothing on 76 years of US data; the Indian figures swing sign between halves.

## 9. Cricket and national mood

The test covers India's 17 ICC knockout or final results, 2003–2025 (12 losses, 5 wins), against the next trading day.
- After losses the Sensex rose **+0.17%** on average (up 58% of the time) and the Nifty +0.50%, against a normal day's +0.04%.
- That's the opposite of the "sad fans sell" story (p 0.63–0.89), and the sample is small.
- The academic "sports sentiment" effect comes from football in countries where a single sport dominates national mood. In India the market shrugs.

## 10. Machine-found cycles and the "Nifty birth chart"

**Frozen cycles:** the 3 strongest cycles in weekly prices were found in the first half of the data, frozen, and projected into the second half to forecast each 13-week move.

| | Training | Cycles found (weeks) | Test: rank corr (p vs random phase) | Direction right | Always-up |
|---|---|---|---|---|---|
| S&P 500 | 1950–1987 | 991, 661, 496 | −0.04 (0.62) | 44% | 70% |
| Sensex | 1997–2011 | 379, 189, 108 | −0.02 (0.53) | 48% | 67% |

Cycles that fit the past perfectly have no forecasting value once frozen. That settles the fixed-cycle question with an unconstrained method: it isn't just the named cycles (Hurst, Gann, Kondratiev) that fail, but whatever cycles the data itself prefers.

**Nifty birth chart** (base date 3 Nov 1995; natal Sun 10° Scorpio, Moon 22° Pisces, tropical):

| Transit rule | Nifty 6 m (on / off) | Sensex 6 m (on / off) | Episodes right (base) |
|---|---|---|---|
| Saturn hard aspect to natal Sun/Moon (bearish) | +9.0% / +2.7% | +10.9% / +3.9% | 19–20% (base 33%): **wrong way** |
| Jupiter conjunct/trine natal Sun/Moon (bullish) | +5.2% / +3.7% | +6.5% / +5.0% | 76–88% (base 67%), p 0.21–0.29 |
| Outer planets hard aspect to natal Sun/Moon (bearish) | +6.3% / +2.7% | +7.5% / +2.9% | 57–58% (base 33%), p 0.06–0.16 |

- On all months, every rule goes the wrong way or does nothing.
- The outer-planet rule's episode count (7 of 12 Sensex episodes followed by a fall) is the kind of near-miss that 13 earlier astrology rules also produced, and the all-months test contradicts it (p 0.90).
- For the record, that rule is active Feb–Aug and Dec 2027.

## What the ten directions add up to

1. **Fixed-length cycles are now ruled out four ways:** named cycles (Hurst, Gann, Kondratiev, Benner), planetary cycles (about 50 rules), creator calls, and machine-found cycles frozen out of sample.
2. **What survives in this repo has a mechanism and isn't a fixed clock:**
   - the expiry-to-month-start flow window (strongest)
   - turn of the month
   - the midterm-year pattern (US)
   - valuation over 3–5 years
   - the yield curve for recessions
   - volatility clustering
   - possibly the dollar cycle for Indian stocks
3. **Shocks with a real economic chain (monsoon, festive demand) mostly don't reach the index**, because they're either known in advance or swamped by bigger forces. They show, if anywhere, in single sectors (autos at Diwali).

## Caveats

- Each wild direction got one honest test, not a full study. Multiple testing across about 60 checks here means a p of 0.05–0.10 should be expected a few times by luck.
- **Cricket dates** are from public records (day of result, IST). The 2026 T20 World Cup is left out.
- **Hindu-calendar windows** use astronomical new and full moons, so traditional panchang dates can differ by a day.
- **BIS credit data** is lagged one quarter to avoid look-ahead.
- **Gold in rupees** is COMEX gold × USD/INR, which differs slightly from MCX prices.
