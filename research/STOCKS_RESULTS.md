# Single stocks and the results-season clock

*Run 17 Dec 2026. Pre-registered as #9 in [PREREGISTRATION.md](PREREGISTRATION.md) (H9.1–H9.4). Code: [`stocks_results.py`](stocks_results.py), [`fetch_nifty200.py`](fetch_nifty200.py); raw numbers: [`out/stocks_results.json`](out/stocks_results.json).*

## The short version

Company results are the one calendar every stock has. Four questions, on 9,250 quarterly results from 186 of today's Nifty 200 companies, April 2010 to February 2025:

| | Question | Answer | Verdict |
|---|---|---|---|
| H9.1 | Do stocks keep drifting the way they jumped on results? | Best-fifth minus worst-fifth: **+1.5% over the next 60 days** (95%: 0.4 to 2.6). All of it came after 2017, and part is survivorship | **Partly** |
| H9.2 | Do stocks earn extra in results week? | −0.9 bp/day, p 0.70 | **No** |
| H9.3 | Do early reporters predict the rest of their industry? | Rank correlation −0.02 over 597 industry-seasons, p 0.61 | **No** |
| H9.4 | Do single stocks have their own cycles? | 6 of 167 stocks below p 0.05, with 8.3 expected by luck. **None** survive correction | **"No cycles" holds up** |

Something not predicted turned up: stocks rise about **0.25% in the 4 days *before* results** (see below).

## Data

- **Results dates** come from NSE's own filings page, with the time of filing. The pre-registered fallback (guessing dates from volume spikes) wasn't needed. NSE's old feed stops in February 2025, when companies moved to a new filing format, so newer results are missing.
- **Do the dates line up?** Yes. Volume is 1.75× normal on day 0, and moves are 1.73× normal. Day −1 is busy too (1.44×), because a filing can trail the announcement by a few hours. So the reaction is measured from day −1 to day +1, and drift starts only after day +1 closes.
- Every return is measured against the average of all the stocks on that day.

## H9.1 Drift after results

Stocks are sorted by their 3-day reaction, with cut-offs from the previous season so nothing looks ahead.

| Reaction group | Average reaction | Next 20 days | Next 60 days |
|---|---|---|---|
| Worst fifth | −6.4% | −0.2% | −0.3% |
| 2nd | −2.2% | −0.4% | −0.6% |
| Middle | −0.2% | −0.3% | −0.5% |
| 4th | +1.8% | +0.4% | +0.5% |
| Best fifth | +6.6% | +0.7% | **+1.0%** |

- As a daily long-short portfolio: +2.3 bp/day, p 0.029. After Holm correction it no longer passes.
- **The halves disagree:** −0.5 bp/day to 2017, +5.1 after. The spread was positive in 59% of seasons.
- **Survivorship matters.** Today's Nifty 200 holds the companies that did well, and a stock on a long run shows good reactions followed by more gains. Removing each stock's own average return cuts the daily spread to +1.6 bp (p 0.13). On the 137 stocks listed since 2010 it is +2.1 (p 0.04).
- Nearly all of it is on the buy side, and it is measured before costs.

## H9.2 and the run-up

| Days around results | Extra return per day | p | Both halves |
|---|---|---|---|
| −10 to −6 | +1.4 bp | 0.31 | No |
| **−5 to −2** | **+6.1 bp** | **0.0001** | **+5.4, +6.8** |
| −2 to +2 (the pre-registered test) | −0.9 bp | 0.70 | No |
| +2 to +6 | −2.6 bp | 0.11 | Same sign |

Each stock is compared with its own average on other days, so a strong stock can't create this. The pattern, a rise into the news and nothing after, has been reported in other countries. It was found after looking, so it is a **candidate, not a finding**. About 0.25% per stock is also close to the cost of trading it.

## H9.4 No stock has its own clock

For each stock with 8+ years of data, the strongest cycle between 2 months and 4 years in its weekly returns was compared with 5,000 simulated series that have the same shocks and short-term momentum, but no cycle. Six stocks in 167 fell below p 0.05 on raw returns and eight on market-adjusted returns, against 8.3 expected from luck. At a 10% false-discovery rate, none survive. Anyone selling a cycle for a particular stock is selling one of those lucky few.

## Limits

- Survivorship: companies that fell out of the index aren't here. The comparison is between stocks, which limits the problem but doesn't remove it.
- No estimate data, so "surprise" is the price reaction rather than earnings against forecasts.
- Yahoo prices are adjusted for splits but not for every demerger. One-day moves above 50% are dropped.
