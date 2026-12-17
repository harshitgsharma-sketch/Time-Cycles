# Fake gurus: how good does pure luck look?

*Run 14 Dec 2026. Pre-registered as #6 in [PREREGISTRATION.md](PREREGISTRATION.md) (H6.1–H6.3). Code: [`fake_gurus.py`](fake_gurus.py); raw numbers: [`out/fake_gurus.json`](out/fake_gurus.json).*

## Why

A forecaster with a good record isn't necessarily skilled. Thousands of people make market calls, and the ones we hear about are the ones whose calls happened to work. This study builds the luck benchmark three ways, then places real records against it.

## H6.1 Where do the scored creators sit against matched luck?

Each creator's actual calls were kept on the same dates, with the same bull/bear mix. The directions were shuffled 20,000 times, and separately the same number of calls was placed on random dates in the same span. The "luck percentile" is the share of fakes the real record beats.

| Creator (index) | Calls | 21-day hit rate | Always-long hit rate | Luck percentile (shuffled / random dates) | 63-day percentile |
|---|---|---|---|---|---|
| David Hickson, Hurst cycles (S&P 500) | 142 | 54.2% | 61.3% | **90th / 95th** | 71st |
| Sharad Jhunjhunwala (Nifty) | 27 | 40.7% | 55.6% | 11th / 15th | 23rd |

**Verdict: holds up (no creator beats luck).** Hickson's one-month calls are near the edge, better than 90–95% of fakes, but not past the pre-set 95th-percentile bar, and the edge disappears at three months. Both creators' hit rates are below simply being long. Hickson's case is worth re-scoring with the forward ledger as his calls continue (#1).

## H6.2 Discovering astrology and calendar "rules" by search

- **The search:** 2,780 conditions (sidereal planet signs, retrogrades, aspects within 5°, Moon phase and nakshatra, weekday, month, and every fast × slow combination), × bull/bear × 5 horizons (1–21 days). That gave 9,872 rules with at least 40 days in both periods.
- **Discovery** on the Sensex 1997–2011, then each rule followed 2012–2026.

| Selection | Rules | In-sample edge (hit-rate points over the base rate) | Out-of-sample edge | Against shifted-market null |
|---|---|---|---|---|
| Top 1% by edge | 100 | **+26.4** | +0.9 | null average +0.3, 95th pct +3.3 → p 0.40 |
| Top 1% by z-score | 99 | **+21.4** | +1.7 | null average +0.4, 95th pct +3.1 → p 0.23 |

The best "discoveries" read like real astrology: "bull for 21 days when Mars is in Aquarius" (+35 points in sample, +4.7 after), "bear for 21 days when Jupiter is in Sagittarius" (+24, −0.9), "Jupiter square Saturn, bull" (+24, −7.1).

**The trap, and the right null.** Taken naively, the top rules' small out-of-sample gain looks significant (t 2.25), and in-sample and out-of-sample edges are correlated (ρ 0.08, p 10⁻¹⁵). Both are artefacts:
- the rules overlap heavily (the same condition at five horizons);
- slow-planet spans straddle the 2011/2012 split, so one market episode lands on both sides.

The fair null reruns the whole search on the market's returns circularly shifted 200 times. That keeps every planetary pattern and every overlap, and breaks only the link to real returns. It produces the same "persistence" (p 0.23 and 0.40; ρ p 0.10).

**Verdict: holds up (discoveries are luck).** A +21 to +26-point edge found by search shrinks to about +1, which the shifted-market null matches.

## H6.3 How a zero-skill guru becomes famous

Setup: 1,000 gurus with no skill each made one monthly bull/bear call (60% bull) on the real Sensex, 1997–2026 (353 months). The audience follows the 10 best records.

| Fame comes after | Famous top-10's record | Naive p-value of that record | Their hit rate *after* becoming famous |
|---|---|---|---|
| 2 years | 75% (best 83%) | 0.011 | 52% |
| 3 years | 71% (best 75%) | 0.006 | 52% |
| 5 years | 66% (best 68%) | 0.007 | 54% |

- 12% of zero-skill gurus beat 60% over their first three years.
- **To tell a true 55% caller from luck** (80% power, 5% one-sided) takes **620 calls**, more than 50 years of monthly calls. A true 60% caller needs 158.
- A famous guru's "p < 0.01" record is exactly what selecting the luckiest 1% of 1,000 produces.

**Verdict (descriptive, as pre-registered):** a three-year 70%+ record is the *expected* result for the best of a thousand people with no skill. After fame, their calls fall back to the market's base rate.

## Bottom line

- With these numbers, luck explains every record this repo has scored.
- Searching thousands of astrological rules reliably "finds" some that worked by 20+ points, and they stop working.
- Fame is a selection effect that looks exactly like skill for years.

The only defence is the one in [#1, the forward ledger](LEDGER.md): fix the rule first, then score it only on calls made *after* it was fixed.
