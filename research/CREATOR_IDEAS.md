# YouTuber trading ideas, tested on the Nifty

*Run 5 Dec 2026. Code: [`creator_ideas.py`](creator_ideas.py). Raw numbers: [`out/creator_ideas.json`](out/creator_ideas.json). Data: Yahoo daily closes, Nifty 50 and Nifty Bank, Sep 2007 – Dec 2026 (4,714 days).*

The ideas come from three channels, studied with the [`youtube-channel-insights`](../.claude/skills/youtube-channel-insights/SKILL.md) skill: **Malkansview** (Vishal Malkan: RSI systems), **Ashish Kyal** (Elliott wave, time cycles, volatility) and **Sharad Jhunjhunwala** (Gann, "footprints"; his calls are scored in [CREATOR_CALLS.md](CREATOR_CALLS.md)). Several of their other claims were already tested and rejected in [NIFTY_FINDINGS.md](NIFTY_FINDINGS.md): equinox turns, Moon and lunar cycles, Gann Square-of-Nine price "magnets", and Gann day counts. Elliott waves can't be tested, because the count is decided after the fact.

**How each idea is tested:** the signal is rebuilt from scratch on 500 random price paths. Each path is made by stitching together 20-day blocks of real Nifty returns, so it keeps the drift, fat tails and short-term clustering of the real market. p is the share of random paths that look at least as good as the real Nifty, in the direction the creator claims. Results are also split into 2007–2016 and 2017–2026.

## The short version

| Idea (source) | What the creator says | What the Nifty did | Verdict |
|---|---|---|---|
| **GFS bull**: daily, weekly and monthly RSI all > 60 (Malkan) | Strong uptrend: be long | Next 1 and 3 months: no better than average (edge 0.0% and −0.2%, p 0.49 and 0.50) | **No return edge.** It does mark calmer markets: next-month volatility 13% vs 17% normally |
| **GFS bear**: all three RSIs < 40 (Malkan) | Downtrend: stay out or short | Only 0.3% of days in 19 years (crash weeks of 2008 and 2020) | **Too rare to test** |
| **Bull range**: daily RSI held 40–80 for 40 days (Malkan) | Buy dips, trend intact | −0.25% (1 month), −0.6% (3 months) vs average; p 0.66 | **No** |
| **Bear range**: daily RSI held 20–60 for 40 days (Malkan) | Sell rallies | **Opposite**: +2.4% (1 month) and +4.1% (3 months) *above* average, in both halves | **Fails, wrong way round.** Mostly days deep in the 2008 and 2020 falls, just before the rebounds. Bought on the *first* day of a bear range (28 episodes), the next 3 months were ordinary (+1.2%, up 57% of the time) |
| **Value Buy**: monthly RSI 35–50 and weekly RSI crossing up through 40 (Malkan) | A low-risk entry in a long-term uptrend | +4.2% (1 month, p 0.006) and +7.2% (3 months, p 0.03) above average | **Promising, but only 6 episodes** (Nov 2011, May 2012, Jan 2016, Apr 2020, May 2026, Sep 2026). 5 of 5 completed ones were up 3 months later, which staying long gets 11% of the time by luck. Three of six were *down* a month later. Not enough to rely on |
| **Volatility squeeze**: 10-day volatility at a 2-year low (Kyal) | A big move is coming | **Opposite**: the next 20 days were calmer (volatility 0.72× normal; random paths give 0.85×), and moves were smaller (0.78×) | **No.** Calm tends to stay calm, as the repo's volatility-clustering result predicts. Slight upward tilt after (64% up vs 60%) |
| **Short-horizon analogs**: the 10 past windows shaped most like the last 40/60 days (Kyal "1995/1997 repeating", Sharad "footprints") | History repeats | Rank correlation of forecast with outcome 0.02 (1 month, p 0.29) and −0.08 (3 months, p 0.85); direction right 52% vs 58–64% for always-long | **No.** Same verdict as the 3–5-year analogs tried earlier |
| **Banks lead**: BankNifty beating the Nifty over 1 or 3 months (Malkan) | Healthy market, Nifty follows up | Rank correlation with the Nifty's next month −0.02 (p 0.51–0.55), slightly negative in both halves | **No** |

**Bottom line:** none of the testable rules from these channels predicts Nifty returns better than random paths do. Two findings go the *opposite* way from the creators' claims: calm comes before more calm, not storms, and RSI bear ranges were followed by above-average returns. The only lead worth tracking is **Malkan's Value Buy** (a monthly RSI pullback in a long uptrend). It's consistent with the repo's earlier findings that buying weakness in a rising market pays and that the yearly returns pull back. But 6 episodes can't establish it.

## What does hold up, and links to the repo's earlier results

- **RSI regimes describe risk, not return.** When all three timeframes are above 60, the next month's volatility is 13% vs 17% normally; in a bear range it's 22%. This matches NIFTY_FINDINGS: above the 200-day average, risk is lower but returns aren't significantly higher.
- **Volatility clusters.** Low volatility predicts low volatility. This is the Nifty's one reliable rhythm (NIFTY_FINDINGS §2), and it contradicts the "squeeze before a big move" claim at the 20-day horizon.

## Caveats

1. **Yahoo's Nifty starts Sep 2007**, so 19 years. The NSE 1990+ file used in NIFTY_FINDINGS isn't in this checkout; rerunning on it would add 17 years, which matters most for the rare signals (GFS bear, Value Buy).
2. **Multiple testing:** 10 RSI tests (5 signals × 2 horizons). With a Holm correction, Value Buy's best p (0.006) becomes about 0.06.
3. The rule thresholds (RSI 14, 40/60, 40-day window, 2-year low for volatility, 10 nearest windows) follow how the creators describe them. Other reasonable settings weren't tried, deliberately, to avoid tuning to the data.
4. Only Nifty index signals were tested. The creators mostly apply these rules to individual stocks and sectors, where results could differ.

## Next steps

- Rerun on the NSE 1990–2026 closes for more episodes of Value Buy and GFS bear.
- Score Ashish Kyal's dated public calls with [`creator_calls.py`](creator_calls.py). His titles carry many dated targets ("25700 before Budget", "mark 12th December").
