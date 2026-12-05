# Flow and mechanism cycles: forced flows, the monsoon chain, retail waves

*Run 5 Dec 2026. Code: [`flows_calendar.py`](flows_calendar.py), [`monsoon_chain.py`](monsoon_chain.py), [`retail_waves.py`](retail_waves.py). Raw numbers: `out/flows_calendar.json`, `out/monsoon_chain.json`, `out/retail_waves.json`. Data added: [`monsoon/monsoon_years.csv`](monsoon/monsoon_years.csv), [`retail/google_trends_india.csv`](retail/google_trends_india.csv).*

The earlier work ([CREATOR_CYCLES.md](CREATOR_CYCLES.md), [ASTRO_LONG.md](ASTRO_LONG.md), [SECTOR_FINDINGS.md](SECTOR_FINDINGS.md)) found that fixed-length clocks fail and money flows work. These three directions look for cycles with a cause: someone who must buy or sell on a known date, a weather shock that moves farm income, and waves of new retail money.

## The short version

| Direction | Verdict | Key number |
|---|---|---|
| **1. Forced-flow calendar** | **Yes, the strongest timing result in the repo.** The days from the day after monthly F&O expiry to the 3rd trading day of the next month carry most of the market's gains | 23% of trading days earned **86–88%** of all Sensex/Nifty gains since 2000/2007 (61–65% since 2016). The same window shifted anywhere else in the month never does as well |
| | Quarter-end, advance-tax dates | Suggestive, fading: quarter-end +13.7 bp/day on the Sensex (p 0.009), advance-tax week −14.6 bp/day (p 0.006); both weaker since 2012 |
| | Budget, March, April, MSCI, December | Volatility only (Budget ±2 days moves 1.3× normal) or nothing |
| **2. Monsoon chain** | **Each economic link is real, but the stock-market link isn't.** El Niño → drought → lower farm output, yes; drought → lower stocks, no | 60% of El Niño years were droughts vs 13% of others (p 0.0004); farm output −2.7% in droughts vs +4.8% (p < 0.001); Sensex next 12 months after a drought **+23%** vs +10% (opposite of the claim, 5 cases) |
| **3. Retail participation waves** | **No standalone signal.** Search surges mark both tops and bottoms; once the past year's move is accounted for they add little | Interest surges after a rally: next 12 months 4–7 pts below other rising months; after a fall: 10–19 pts above other falling months; p 0.07–0.31, mostly the 2008 and 2020 episodes |

## 1. The forced-flow calendar

Eleven dated flow events were tested on the Nifty (2007–) and the Sensex (1997–). Each was compared with the same windows placed at random days in the same year, 5,000 times.

| Event (window) | Claim | Sensex: excess return, bp/day (p) | Nifty: excess (p) | Halves (Sensex) |
|---|---|---|---|---|
| **5 days after F&O expiry** | – | **+12.0 (p < 0.001, survives Holm)** | **+9.5 (0.009)** | +18 / +7 |
| Quarter-end (last 5 days) | up | +13.7 (0.009) | +8.7 (0.09) | +24 / +3 |
| Advance-tax drain (5 days to the 15th of Mar/Jun/Sep/Dec) | down | −14.6 (0.006) | −5.0 (0.21) | −23 / −7 |
| F&O expiry week | – | −0.8 (0.82) | −2.4 (0.52) | |
| MSCI rebalance week | – | +4.0 (0.50) | +5.2 (0.43) | |
| New quarter (first 5 days) | down | +11.3 (0.98) | +5.2 (0.79) | |
| March tax-loss window | down | +1.4 (0.56); volatility 1.2× (p 0.04) | +8.3; volatility 1.3× (p 0.01) | |
| April rebound | up | +6.4 (0.22); volatility 1.2× | +12.2 (0.08) | |
| December FII year-end | – | +9.6 (0.23) | +4.6 (0.59) | |
| Union Budget ±2 days | – | −7.0 (0.55); **volatility 1.34× (p 0.004)** | −8.5; volatility 1.31× (p 0.03) | |
| Early-month SIP window (first 10 days) | up | +2.3 (0.13) | +0.8 (0.36) | |

**The main finding: the "expiry-to-month-start" window.** The 5 days after expiry overlap the turn of the month (the repo's one known calendar effect) on 69% of their days. Joined up, they form one window: from the day after monthly expiry (last Thursday; last Tuesday since Sep 2025) to the 3rd trading day of the next month, about 5 trading days a month.

| | Share of days | Return in the window | Return on all other days | Share of all gains |
|---|---|---|---|---|
| Nifty 2007–2026 | 23% | **+36%/yr** | +1.4%/yr | **88%** |
| Sensex 2000–2026 | 23% | **+42%/yr** | +2.0%/yr | **86%** |
| Nifty, Apr 2016 on | 23% | +33%/yr | +5.2%/yr | 65% |
| Sensex, Apr 2016 on | 23% | +30%/yr | +5.8%/yr | 61% |

- **Robustness:** the same window slid 3–15 trading days earlier or later never comes close (best: 22.5%/yr on the Nifty, 27.8% on the Sensex; median about 0–3%). It beat the rest of the month in 15 of 20 years on the Nifty and 20 of 27 on the Sensex.
- **Post-expiry days that aren't month-end** still earn more (+11.5 bp/day on the Nifty, +8.6 on the Sensex). So expiry adds to the month-end effect rather than just being a stand-in for it. Expiry and month-end can't be fully separated, though: a joint regression gives each about +7 bp/day, with t about 1.
- **The SIP explanation fails a mechanism check.** If monthly SIP debits (which cluster on the 1st–10th) drove the effect, it should have grown after 2016, when SIP flows rose about tenfold. Instead the month-start excess **shrank**, from 20–23 bp/day before April 2016 to 6–7 bp/day after. More likely explanations: index-futures roll and new-series positioning after expiry, month-end window dressing, and salary-linked flows. Whatever the cause, it's been weakening as more money chases it.
- **Practical reading:** being invested only in that window would have earned most of the market's return with about a quarter of the exposure. That means lower risk, not more return: buy-and-hold still earned more in total since 2016, and roughly 24 trades a year cost real money. It's a timing tool for adding money (for example, invest new money at expiry), not a reason to trade around the market.

**Other flow events:**
- Quarter-end strength and the advance-tax liquidity drain have the predicted sign in both halves, but both faded after about 2012 and neither survives correction.
- The Budget is a volatility event, not a direction event.
- MSCI rebalancing, December FII year-end and the March/April tax story show nothing in prices beyond higher volatility in late March and early April.

## 2. The monsoon chain: El Niño → drought → farm output → stocks

| Link | Data | Result |
|---|---|---|
| El Niño → drought | NOAA ONI (Jun–Sep), 1950–2026; IITM/IMD drought years (rainfall below −10% of normal) | **Real.** 9 of 15 El Niño years were droughts (60%), against 13% of other years. Fisher p 0.0004 |
| Drought → farm output | World Bank India agriculture growth, 1961–2025 | **Real.** −2.7% in drought years vs +4.8% (p < 0.001); output fell in 12 of 15 droughts (1979: −12.8%) |
| Drought → stocks | Sensex from 30 Sep of the drought year | **No, if anything the opposite.** Next 12 months: drought years +23% vs +10% (2002 +49%, 2004 +55%, 2009 +17%, 2014 −2%, 2015 +7%). Next 3 and 6 months: no difference. During the season: no difference (+4.7% vs +4.8%) |
| Drought → rural sectors | Nifty Auto and FMCG relative to the Nifty, 2011– | Only 2 drought years. Auto *beat* the Nifty after both; FMCG flat. Nothing to test |

**Why the chain breaks:**
- Agriculture is about 15% of GDP and a far smaller share of listed profits.
- Governments respond with support.
- Droughts in 2002, 2004 and 2009 came near market lows, so the recovery that followed swamps the farm shock.

The chain is real for the economy and for agriculture-linked prices, but not for the index.

**Live:** 2026 is a strong El Niño year (Jun–Sep ONI +1.96) and the monsoon ended at 87% of normal, the first drought since 2015. History says farm output should fall in FY2026–27. It does *not* say the index will.

## 3. Retail participation waves (Google Trends, India, 2004–2026)

The signal for each search term is this month's interest relative to its own previous 24 months, so there's no look-ahead. It was checked against the Sensex's next 6, 12 and 24 months, with the search series rotated against the market as the null.

| Search term | Correlation with the next 12 months (p) | Top-fifth surge months: next 12 months vs other months | 20% fall within 12 months: surge vs other |
|---|---|---|---|
| "demat account" | +0.09 (0.67) | +9.5% vs +11.2% | 14% vs 11% |
| "share market" | +0.03 (0.61) | +7.1% vs +11.8% | 22% vs 9% |
| "how to invest in share market" | +0.14 (0.75) | +6.1% vs +12.1% | 14% vs 11% |
| "ipo" | −0.17 (0.28); 24 months −0.28 (p 0.049) | +6.4% vs +12.0% | 10% vs 12% |
| "stock market crash" | −0.08 (0.56) | +11.5% vs +10.6% | 6% vs 13% |

- **No term predicts on its own.** Correlations flip between halves; none survives correction.
- **Retail attention spikes at both extremes.** Searches for "share market" peaked in January 2008, at the top, and in March 2020, at the bottom. Split by what the market did over the previous 12 months, every term tells the same story:
  - a surge *after a rally* (euphoria) was followed by **4–7 pts less** than other rising months
  - a surge *after a fall* (panic) by **10–19 pts more** than other falling months (p 0.07–0.10 for four of five terms; driven by 2008–09 and 2020)
- But most of that is "buy after a fall", which the price already tells you: any month after a down year was followed by +23% on average, and after a 15%+ fall by +53%. The search data adds a small, unproven amount on top.
- **"IPO" interest** is the closest thing to a froth gauge: higher IPO search interest went with lower returns over the next 24 months (rank correlation −0.28, p 0.049). That's one test of fifteen, and the IPO calendar itself (frenzies in 2007, 2017, 2021, 2024) would be a better measure.
- **Now (November 2026):** every term is *below* its 24-month median ("how to invest" −0.51, "ipo" −0.44), so retail interest is cooling, not euphoric.

## What this adds to the time-cycle research

1. **A real, causal monthly cycle exists: the expiry-to-month-start window.** It's the biggest timing effect found in this repo. It has a structural cause (the derivatives roll and month-end flows), shows in both indices and both eras, and is fading as it's exploited. It's worth adding to the dashboards (Seasons and Turns / Period Patterns) and tracking each year, including how it behaves since expiry moved to Tuesdays in September 2025.
2. **Mechanism chains need every link tested.** The monsoon chain works for the economy and fails at the market. Plenty of "macro cycles" probably break the same way.
3. **Sentiment is two-sided.** Attention measures peak at both tops and bottoms, so they need the price context. Without it, they say nothing.

## Caveats

- **Expiry dates are computed by rule** (last Thursday until Aug 2025, last Tuesday since; earlier trading day on holidays). Holiday shifts are handled with real trading days. NSE's few one-off expiry changes aren't modelled.
- **The Budget date list** is from public records (end-February until 2016, 1 February since, July in election years).
- **Monsoon data has gaps.** 1871–2015 drought and flood years come from IITM's published list (±10% of normal). 2016–2026 come from IMD end-of-season figures (2014 88%, 2021 99%, 2022 106%, 2023 94%, 2024 108%, 2025 108%, 2026 87%). The 2016–2020 values weren't retrieved, but none of those years was a drought or flood year, which is all the test uses. A continuous rainfall series (IITM and IRI downloads now need sign-in) would allow a dose-response test.
- **Google Trends** values are sampled and rescaled each time they're pulled, so a re-pull can differ by a few points. Early years (2004–2008) have small search volumes and some zero months.
- **Demat account and SIP series** (NSDL/CDSL, AMFI) weren't available as clean monthly downloads. They would be the next data to add for direction 3.
