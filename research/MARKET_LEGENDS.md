# Market legends and their clocks: what our tests say

*Added 22 Dec 2026. Profiles: [`legends/`](legends/), copied from the `market-legends` Claude skill (`~/.claude/skills/market-legends/`), which stays the source of truth.*

The market-legends council is 12 traders and investors whose lessons are used to argue a decision from several sides. Nine of them, the **Cycles & Timing wing**, claim that markets keep time: debt cycles, liquidity cycles, sentiment pendulums, wave counts, nested cycles, anniversary dates. This repo exists to test claims like that, so this page puts each legend's clock next to what our tests found.

**Short version:** the legends whose "cycle" is a **mechanism** (credit, liquidity, valuation, sentiment) line up with where this repo does find signal. The legends whose cycle is a **clock** (Gann, Hurst, Armstrong, Elliott) do no better than random on our data.

## The roster

| Legend | Profile | Claimed cycle or timing rule | Evidence grade (track record) |
|---|---|---|---|
| Jim Simons | [jim-simons.md](legends/jim-simons.md) | None: small statistical edges, tested out-of-sample | A |
| Paul Tudor Jones | [paul-tudor-jones.md](legends/paul-tudor-jones.md) | 200-day average; history rhymes (1929 overlay) | A |
| Victor Niederhoffer | [victor-niederhoffer.md](legends/victor-niederhoffer.md) | Count base rates; mean reversion | A (incl. blow-ups) |
| Ray Dalio | [ray-dalio.md](legends/ray-dalio.md) | Short-term debt cycle ~5–10 yr; long-term ~50–100 yr; Big Cycle | A |
| Howard Marks | [howard-marks.md](legends/howard-marks.md) | Psychology pendulum; credit cycle; "take the temperature" | A |
| Stanley Druckenmiller | [stanley-druckenmiller.md](legends/stanley-druckenmiller.md) | Fed and liquidity cycle, 18–24 months ahead | A |
| Jesse Livermore | [jesse-livermore.md](legends/jesse-livermore.md) | Pivotal points; "the time element" | B |
| Tom DeMark | [tom-demark.md](legends/tom-demark.md) | TD Sequential 9/13 exhaustion counts | B |
| J.M. Hurst | [jm-hurst.md](legends/jm-hurst.md) | Nested harmonic cycles, 18 yr down to 5 days | C |
| Elliott & Prechter | [elliott-prechter.md](legends/elliott-prechter.md) | 5-3 waves; Fibonacci price and time | C |
| W.D. Gann | [wd-gann.md](legends/wd-gann.md) | Anniversary dates, time counts, Square of Nine | C |
| Martin Armstrong | [martin-armstrong.md](legends/martin-armstrong.md) | 8.6-year Economic Confidence Model (π × 1,000 days) | C (fraud conviction) |

## Each clock against our tests

| Legend's claim | Our test | Verdict | Where |
|---|---|---|---|
| **Gann:** time counts, anniversaries, seasonal dates, Fibonacci time, Square of Nine | 141 Nifty turns (10% swings, with 5% and 20% checks) vs block-bootstrapped random paths | **No.** All 5 adjusted p = 1.00. A fifth of all days land near *some* Gann count, which is why the rules feel convincing | [NIFTY_FINDINGS.md](NIFTY_FINDINGS.md) §3 |
| **Hurst:** 20-week, 40-week, 18-month, 54-month cycles | Nifty from 1990 with a local bar; spacing of actual lows | **No** on the Nifty (best strength 1.46 vs bar 2.50); lows are *less* regular than fixed cycles | [NIFTY_FINDINGS.md](NIFTY_FINDINGS.md) §1 |
| **Hurst** on the S&P 500 | Relaxed 5-method scan | 20-week and 54-month pass only the relaxed bar; a scan this size throws up that many from noise | [CYCLE_STRENGTH.md](CYCLE_STRENGTH.md) |
| **Hurst in practice** (David Hickson's dated S&P calls) | 142 calls scored against always-long | Weak timing hint, **no usable edge**; made less than staying long at every horizon | [HICKSON_CALLS.md](HICKSON_CALLS.md) |
| **Armstrong:** ECM turn dates every 2.15 years from 1985.65 | 20 dates in S&P 500 daily history vs random phases | **No.** Swing turn within a month 45% vs 35% for any date (p 0.31); next 3-month move exactly average | [CREATOR_CYCLES.md](CREATOR_CYCLES.md) §2 |
| **Elliott & Prechter:** wave counts | Not tested | **Untestable as stated.** Counts are fixed after the fact, so there's no rule to test in advance | [NIFTY_FINDINGS.md](NIFTY_FINDINGS.md) |
| **Dalio:** short-term debt cycle ≈ business cycle | Economic waves (Kitchin, Juglar, Kuznets) and market cycle scans | The strongest market rhythm is a loose ~3.4-year (Kitchin-length) swing, 2–3× noise but failing the strict bar and out-of-sample checks. **A context hint, not a timing tool** | [CYCLE_STRENGTH.md](CYCLE_STRENGTH.md) |
| **Dalio / Druckenmiller:** credit and liquidity drive markets | Credit and monetary areas (3, 4); relaxed scan across the repo | **Consistent.** Where the extra signal sits is in mechanisms (flows, valuation, credit via the yield curve, momentum), not clocks | [CYCLE_STRENGTH.md](CYCLE_STRENGTH.md) "Answer" |
| **Marks:** valuation and temperature set future returns | Nifty valuation tests | **Consistent.** Cheap markets paid more over the next few years (less reliably since 2012) | [NIFTY_FINDINGS.md](NIFTY_FINDINGS.md) |
| **PTJ:** stay above the 200-day average | Nifty trend filter | **Risk, not return.** Below the average, daily moves are bigger (1.77% vs 1.36%); the return gap (9.6% vs 14.5% a year) is not significant | [NIFTY_SCORECARD.md](NIFTY_SCORECARD.md) #5 |
| **Presidential / 4-year cycle** (often cited alongside Dalio's short cycle) | S&P since 1871 | **No** for the Jan–Jan cycle; the midterm-year low **holds in the US since 1950** | [CREATOR_CYCLES.md](CREATOR_CYCLES.md) §3 |
| **Livermore:** breakouts at pivotal points | Breakout and trend-efficiency features on the Nifty | **No** (p 0.45–0.75) as a standalone timing signal | [NIFTY_SCORECARD.md](NIFTY_SCORECARD.md) |
| **DeMark:** TD Sequential 9/13 | Not yet tested | **Open.** The rules are objective, so it can be tested the same way as the Gann rules | — |

## What this means for the council

- **Downgrade the clocks.** Gann, Hurst and Armstrong failed our tests outright; Elliott can't be tested. On the council they can, at most, flag a window to watch, which Simons will then ask to see tested.
- **Upweight the mechanisms.** Valuation (Marks), credit and liquidity (Dalio, Druckenmiller) and the risk side of trend (PTJ) are where this repo finds information.
- **Next tests worth running:** DeMark's TD Sequential on the Nifty and sector indices; Livermore's pivotal-point rule with his own follow-through exit; Marks's temperature checklist as a composite score; Druckenmiller's "18–24 months ahead" as a lead test of RBI and Fed policy changes on the Nifty.
