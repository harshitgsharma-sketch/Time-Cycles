# A mood index from YouTube titles

*Run 17 Dec 2026. Pre-registered as #8 in [PREREGISTRATION.md](PREREGISTRATION.md) (H8.1–H8.3). Code: [`creator_mood.py`](creator_mood.py), [`mood_lexicon.py`](mood_lexicon.py); raw numbers: [`out/creator_mood.json`](out/creator_mood.json).*

**Short answer: titles carry almost no mood, and what there is doesn't predict returns.** Nine titles in ten take no side. The idea of fading bullish YouTubers gets no support here.

| | Claim | Result (233 weeks, Jun 2020 – Dec 2026) | Verdict |
|---|---|---|---|
| H8.1 | Creators turn bullish after the Nifty rises | +0.07 SD per SD, p 0.15 | **Not proven** |
| H8.2 | When creators are bullish, the Nifty then does worse | +0.04, +0.02, +0.03 SD at 4, 8 and 12 weeks (the wrong sign), best p 0.53 | **No** |
| H8.3 | Disagreement between creators comes before volatility | +0.10 SD, p 0.033; 0.10 after correction | **Partly**: a hint |

After the most bullish fifth of weeks the Nifty gained 1.7% over the next four, and after the most bearish fifth 1.4%.

## How it was built

- **Word list first.** 130 bullish and bearish words and phrases in English, Hinglish and Hindi were fixed before any title was collected. A title scores +1, 0 or −1.
- **Five channels, 7,270 titles:** P R Sundar, Indiacharts, Astro Naresh, Bramesh (Gann and astro) and AstroStocks. Only dates and scores are stored, not the titles.
- **Dates:** every 8th video's date was read from its page, and the ones between were spread evenly.
- **Weekly mood** is each channel's average score that week minus its own past average, averaged over at least two channels.

| Channel | Titles | Share that take a side | Average score |
|---|---|---|---|
| Indiacharts | 706 | 25% | +0.01 |
| P R Sundar | 1,847 | 20% | +0.01 |
| Bramesh | 1,362 | 10% | −0.05 |
| Astro Naresh | 1,443 | 9% | −0.03 |
| AstroStocks | 1,912 | 0.3% (dropped) | 0.00 |

## Honest problems

- **The result depended on a data fix.** In a first run with every video included, mood did follow price (p 0.03) and the contrarian sign was right at 12 weeks (p 0.07). But some dated videos were months apart, so videos could land in the wrong week, even after the move they were reacting to. Keeping only videos bracketed by dates at most 21 days apart removed both results. That rule was set after seeing the first run.
- **Small and narrow:** four usable channels, two of them astrologers. This isn't "retail mood".
- **Titles are marketing.** "Pre Market Report 15-Dec" says nothing about the view inside. Transcripts would be better, but slow to collect.
- The word list misses sarcasm, questions ("Crash coming?" counts as bearish) and Hindi phrasing it doesn't know.

## What to use instead

The repo's better mood gauge is money, not words: retail's index-futures position ([POSITIONING.md](POSITIONING.md)) gave a weak hint, where titles gave none.
