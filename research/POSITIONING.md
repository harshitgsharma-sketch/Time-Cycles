# Derivatives positioning: do record FII shorts mark Nifty bottoms?

*Run 6 Dec 2026. Code: [`fetch_participant_oi.py`](fetch_participant_oi.py), [`fii_positioning.py`](fii_positioning.py). Raw numbers: `out/fii_positioning.json`. Data: NSE participant-wise open interest, 3,661 trading days, 3 Jan 2012 – 4 Dec 2026 (3 days had no file; 22 Aug 2013 was dropped because its rows are shifted).*

The idea comes from **Indiacharts** (Rohit Srivastava, [@indiacharts](https://www.youtube.com/@indiacharts), ~2,200 videos), studied with the [`youtube-channel-insights`](../.claude/skills/youtube-channel-insights/SKILL.md) skill. His core timing tool, besides Elliott waves and his own momentum indicator (RMI), is sentiment and positioning: when foreign investors build a record short in index futures, or the crowd's option buying hits an extreme, short covering should lift the market.

Unlike the calendar and planetary ideas tested elsewhere in this repo, this one has a mechanism (forced buying when shorts cover), and the data is public.

## The short version

| Claim | Verdict | Key number (next 20 trading days) |
|---|---|---|
| **FII record short in index futures → bounce** | **No.** No variant tried beats random days with the same prior move | +1.0% vs +0.8% for matched days (p 0.81); 40 episodes |
| FII heavily long → fall | No (if anything, slightly up) | +1.5% vs +0.9% (p 0.45) |
| Retail call-buying extreme (either side) → reversal | No | p 0.52–0.81 |
| **Retail heavily short in index futures → rally** | **A hint, not proven.** It goes up in both halves and in every threshold and window tried, but doesn't survive the multiple-test correction | +3.3% vs +1.0% (p 0.009; Holm-adjusted 0.17); 24 episodes, 83% up |
| Any signal, as a continuous percentile | Nothing | Spearman ρ between −0.05 and +0.03 on 170 non-overlapping 20-day blocks |

**Current reading (4 Dec 2026):** FII long share 24% (81st percentile of the past two years), client long share 65% (24th percentile), client call share 52% (30th percentile). No signal is at an extreme.

## Method

- **Signals** (from each day's close): FII index-futures longs ÷ (longs + shorts); the same for clients (retail); clients' index call longs ÷ (call + put longs).
- **Past-only percentile** against the previous 500 trading days. This avoids look-ahead and tracks the large change in option volumes since 2019. Testing starts in Jan 2013.
- **Events:** the first day a signal enters its bottom or top 10%, with no new event until the horizon has passed.
- **Returns:** Nifty log return from the close of the *next* day (the file comes out after the close), over 5, 20 and 60 trading days.
- **Two nulls, 5,000 draws each:** random eligible days; and random days **matched on the quintile of the prior 20-day move**. Positioning extremes follow big moves, so the matched null asks whether positioning adds anything beyond "the market already fell". It's the fair test.
- **Holm correction** across 18 tests (3 signals × 2 tails × 3 horizons). **Halves:** 2013–2019 and 2020–.

## Results (matched null)

| Signal | Tail | h | n | Mean | Matched | p | Holm | 2013–19 | 2020– |
|---|---|---|---|---|---|---|---|---|---|
| FII long share | bottom 10% (record short) | 5 | 59 | +0.33% | +0.19% | 0.68 | 1.0 | +0.44 | +0.26 |
| | | 20 | 40 | +1.02% | +0.82% | 0.81 | 1.0 | +1.60 | +0.59 |
| | | 60 | 22 | +1.99% | +2.53% | 0.74 | 1.0 | +3.95 | +0.37 |
| FII long share | top 10% | 5 | 56 | +0.73% | +0.23% | 0.058 | 0.99 | +0.17 | +1.21 |
| | | 20 | 36 | +1.45% | +0.93% | 0.44 | 1.0 | | |
| Client long share | bottom 10% (retail short) | 5 | 42 | +0.52% | +0.21% | 0.31 | 1.0 | | |
| | | **20** | **24** | **+3.32%** | **+1.03%** | **0.009** | **0.17** | **+2.44** | **+4.06** |
| | | 60 | 14 | +6.18% | +2.80% | 0.084 | 1.0 | +1.52 | +10.84 |
| Client long share | top 10% | 20 | 37 | +0.66% | +0.84% | 0.82 | 1.0 | | |
| Client call share | bottom 10% | 20 | 61 | +0.99% | +0.87% | 0.81 | 1.0 | | |
| Client call share | top 10% | 20 | 75 | +0.51% | +0.82% | 0.60 | 1.0 | | |

The full table, with every event date, is in `out/fii_positioning.json`.

**Robustness, 20 days ahead, matched null** (rolling window 250/500/1,000 days × tail 5/10/15%):
- *FII record short:* excess return between −0.8 and +0.5 points; p 0.40–0.89 in all 9 variants. The claim fails throughout.
- *Retail heavily short:* excess return between +0.3 and +2.3 points in all 9 variants; p 0.012–0.68 (below 0.05 in 3 of 9). It always points the same way, but the evidence is weak.

## Reading it

- **The "FII record shorts → bounce" story doesn't hold up on 14 years of data.** FII futures positioning mostly follows price (foreign funds hedge or sell into falls). Once the prior fall is accounted for, nothing extra is left. The bounces people remember are balanced by episodes where the market kept falling.
- **The retail mirror is the more interesting side.** When clients are unusually short in index futures relative to their own past two years, the Nifty did better over the next month in both halves. Retail positioning as a contrarian signal is a well-known idea in other markets. Here, 24 episodes and a Holm-adjusted p of 0.17 make it something to watch, not to trade.
- Retail option buying (call vs put longs), Srivastava's "call/put histogram", shows nothing.

## Caveats

- Index futures are a shrinking part of Indian derivatives since the options boom (2019–), so the futures signals may mean less now. The past-only 500-day window adapts, but can't fix that.
- Positions are in contracts, not rupees, and lot sizes changed several times. Ratios (long share) are unaffected because both sides of each ratio change together.
- Only 14 years of data, and the 60-day results rest on 14–23 episodes.
- Elliott waves (his main tool) remain untestable here ([NIFTY_FINDINGS.md](NIFTY_FINDINGS.md)). His other ideas — Nifty-vs-midcap breadth divergence, monthly momentum back to zero after a long correction, and 5+ week losing streaks — are still open.
