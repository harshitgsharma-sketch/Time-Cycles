---
name: youtube-channel-insights
description: Study a market commentator's YouTube channel (given a channel URL or @handle) - list every video, read the public transcripts, map the creator's models and methods, check each against what this Time Cycles repo has already tested, propose new testable ideas for our own analysis, and optionally score the creator's dated market calls against the Nifty. Use when the user shares a YouTube channel, a finance YouTuber, or asks "what can we learn from this channel" or "how good are their calls".
---

# YouTube channel → insights for the Time Cycles research

Goal: turn a creator's videos into (1) a clear map of their methods, (2) a list of ideas **not yet tested** in this repo, written as concrete tests, and (3) when asked, a fair scorecard of their public calls. The creator's claims are hypotheses, never conclusions.

## 0. Ground rules (learned the hard way)

- Use the **built-in browser** (`mcp__Claude_Browser__*`). Load the `anthropic-skills:built-in-browser` skill first if it isn't loaded.
- **Transcripts come from the page's own "Show transcript" panel**, opened by clicking. Don't call YouTube's internal `get_transcript`/`timedtext` endpoints: timedtext returns an empty body, and the internal API call was refused by the permission classifier.
- **Members-only videos can't be read.** Don't ask for the user's password, and don't suggest YouTube Premium (it doesn't unlock members content and doesn't speed up transcripts). Only a channel membership, with the user signing in themselves in the browser pane, would. Record how many videos were skipped.
- Some Hindi videos only have garbled auto-captions (Devanagari phonetics of English words). Skip them and say so.
- Many Indian creators' transcripts come back in **Devanagari Hindi/Hinglish**. The `method`/`calls` keyword filters are English-only and will return almost nothing. Use `MODE = 'full'` with a slice (e.g. segments 0–70, about 5,000 characters) and read the Hindi directly.
- Channels with 500+ videos overflow the tool output if you print every title. Filter titles **inside the page** (regex on `window.__IT`) and print only the matches, or read the saved overflow file with `jq`/Python.
- **Very large channels (1,000+ videos, e.g. Benjamin Cowen's ~3,200):** don't scroll the grid. Fetch the channel's own search page per topic inside the page (`fetch('/@<handle>/search?query=midterm')`, then regex `ytInitialData` for videoId, title, publishedTimeText and viewCountText). Ten topic queries cover the method videos in one call.
- **Check you have the right channel.** Search by name can return a namesake (`@DrThomasMcClellan` is a surgeon, not the market analyst). Some creators have no channel of their own: find them as guests on hub channels (Foundation for the Study of Cycles `@FSCtv` hosts Howell, Williams, Patel and Anderson) or read their site.
- On the newer channel grid, views and age are in each card's `innerText` lines, not in `#metadata-line`.
- Instagram and LinkedIn can't be browsed signed out; cover them by web search, and expect the same people plus viral charts (e.g. Benner) that may already be tested.
- Keep context small: use the extract modes in `scripts/transcript_extract.js`, not full transcripts, unless a video is central.
- Faster bulk option: a local `yt-dlp --write-auto-subs` or `youtube-transcript-api` install, **only with the user's OK** (it downloads software).

## 1. Inventory the channel

1. `navigate` to `https://www.youtube.com/@<handle>/videos`.
2. Run `scripts/list_videos.js` with `javascript_tool`. On big channels it outlives the 45 s limit; poll `window.__V` in a follow-up call, then print the one-line-per-video listing (date | P/M | id | title). It's in the script's comment.
3. Triage by title into: **method** (cycles, Gann, indicators, "explained", training), **calls** (levels, "crash", "ATH", outlooks), **macro/geopolitics**, **other** (philosophy, greetings). Note the date range and members-only count.

## 2. Read the method videos

For each public method video: `navigate`, then run `scripts/transcript_extract.js` with `MODE = 'method'`. Batch 3–6 videos per `browser_batch`. Aim for ~10–20 videos, oldest and newest included, so changes in the method over time show up.

Write down each **model** the creator uses as one line: what it claims, the time scale, and what would prove it wrong. Expect vague claims, such as "a date can give a top *or* a bottom". Turn them into the strongest testable form. For a date that can be a top or a bottom, that means testing **move size**, not direction.

## 3. Compare with what the repo already knows

Read these before proposing anything, so you don't re-propose something already tested:
- `research/NIFTY_FINDINGS.md` (Gann counts, anniversaries, Fibonacci time, Square of Nine, Moon, eclipses, planets, Diwali, month-of-year, turn-of-month, valuation)
- `research/CREATOR_IDEAS.md`, `research/CREATOR_CALLS.md`, `research/CREATOR_CYCLES.md`, `research/HICKSON_CALLS.md`, `research/ASTRO_CREATORS.md` (creators already studied: ~20 financial astrologers incl. Merriman, AstroKapoor, Astro Naresh, KP/Astro Learn, Kaalabiravaa, Groww More, Bramesh; Malkan, Kyal, Sharad; Hickson, Cowen, Williams, McClellan, Armstrong, Howell, Pal, Dalio, Anderson/Patel, FSC, Nenner)
- `research/NIFTY_SCORECARD.md`, `IMPROVEMENTS.md` (each area's backlog; ⏳ items are open)
- `README.md` (the ten areas and the dashboards: period-patterns, nifty-horizons, seasons-turns, nifty-long-run, nifty-calendar)
- `grep -ril <keyword> research areas` for anything specific (e.g. saros, shemitah, analog, FII, decennial)

Sort each model into: **already tested → result**, **partly tested → what's missing**, **new**.

## 4. Propose new angles

For each "new" or "partly tested" model, write a test the repo could run:
- the data (Nifty daily from `cycles.sources.yahoo_daily('^NSEI')` or the NSE file; Shiller for long US history; ephemeris in `research/ephemeris.py`)
- the statistic, and **the null**: block-bootstrap price paths or shuffled dates for timing claims; past-only percentiles to avoid look-ahead; a Holm correction when several are tried; and a split into halves (1990–2007 / 2008–) as this repo does
- what result would count as "holds up"

Rank by plausibility of a real mechanism (flows, valuation, positioning) above pure calendar or astrology, which have failed here before. Recommend one or two to do first.

## 5. (Optional) Score the creator's calls

When the user wants to know if the creator is any good:
1. Pick public videos that make a **clear directional call** on an index (title or transcript). Use `MODE = 'calls'`, which returns the passages with levels and direction words, plus the closing lines. Leave out titles posed as questions.
2. Add rows to `research/creator_calls/<creator>_calls.csv` (format: see `sharad_jhunjhunwala_calls.csv`). Include a short `evidence` quote (under 15 words) for each, a `confidence` (high = explicit, medium = inferred), the stated horizon in trading days, and any stated target or stop.
3. Run `.venv/bin/python research/creator_calls.py research/creator_calls/<creator>_calls.csv`. If there's no `.venv`: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
4. Report the hit rate against always-long and the shuffled-calls null (the fair one), the signed return of following the calls, bull vs bear split, and stated targets reached. Write it up as `research/<CREATOR>_CALLS.md` (model: `research/CREATOR_CALLS.md`). Keep the caveats: who coded the calls, members-only exclusions, overlapping windows.

## 6. Deliver

Answer in chat: what the channel is, its methods in a few bullets, what's already tested (with the result), the new testable ideas, and the recommended next step. Offer to build the top idea. Don't commit or push unless asked (the repo is public).
