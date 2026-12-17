# Twins around the world: does India's calendar replicate in 29 other markets?

*Run 14 Dec 2026. Pre-registered as #7 in [PREREGISTRATION.md](PREREGISTRATION.md) (H7.1–H7.5; deviations noted there). Code: [`world_twins.py`](world_twins.py); raw numbers per market: [`out/world_twins.json`](out/world_twins.json). Data: Yahoo daily index closes from 1993 (or the first year available) to 11 Dec 2026 for 28 markets plus India. Each market's own index-option expiry rule is applied: 3rd Friday (US, Canada, Mexico, Europe), 2nd Friday (Japan), 2nd Thursday (Korea), 3rd Wednesday (Taiwan), 3rd Thursday (Australia), second-last business day (Hong Kong), Wednesday nearest the 15th (Brazil).*

## The short version

| Hypothesis | World result | India | Verdict |
|---|---|---|---|
| H7.1 Turn of month (last day + first 3) beats other days | **+8.9 bp/day pooled, 27 of 28 markets positive** (p < 10⁻²⁰); the world portfolio gives +9.8 (p 0.0002) | +16.9, rank 5 of 29 | **Holds up**, but faded: first half +15.6, second half +3.2, **since 2013 +1.8 (p 0.59)** |
| H7.2 Days after each market's own expiry beat other days, controlling for turn of month | +1.1 bp pooled (p 0.12), 20 markets | +11.8 | **No** |
| — Day +1 after expiry alone (exploratory) | **−5.1 bp** (p 0.002, *negative*) | **+18.8, rank 1 of 21** | India is the exception |
| H7.3 Halloween: Nov–Apr beats May–Oct | **+0.99%/month pooled, all 28 positive**; both halves (+1.28, +0.64); world portfolio +1.16%/month (p 0.010), winter beat summer in 26 of 34 years | **+0.09% (no effect)** | **Holds up** globally; India is the exception |
| H7.4 India's rank (exploratory) | — | Turn of month 5th of 29; day after expiry 1st of 21 | — |
| H7.5 The 30–50-month (Kitchin) band is special: markets align in it more than in neighbouring bands | Alignment 0.78 vs 0.48 for unrelated markets (p 0.003), **but neighbouring bands align about as much** (+0.03, CI −0.03 to +0.08, p 0.20) | — | **No**: global markets move together at every scale; the ~3.4-year band isn't special |

## Three findings that change how to read the Indian results

**1. The turn-of-month fade is global, not Indian.** Across 28 markets, the turn of month averaged about +16 bp a day in the first half of the sample and about +2 since 2013. India's fade ([EFFECT_LIFECYCLE.md](EFFECT_LIFECYCLE.md)) is part of a worldwide decline, consistent with the effect being widely known and traded since the 1990s literature (Ariel 1987; Lakonishok & Smidt 1988; McConnell & Xu 2008).

**2. The day-after-expiry bump is uniquely Indian.** Everywhere else, the day after index-option expiry is slightly *weak* (−5 bp pooled). India's +19 bp is the highest of 21 markets. That is what a mechanism specific to India would produce: India runs by far the world's largest index-options market by contracts traded, and most of its activity is concentrated on a few expiry days. A calendar artefact would show up in other markets too. Together with the SEBI natural experiment ([EXPIRY_EXPERIMENT.md](EXPIRY_EXPERIMENT.md)) and the open-interest link ([EFFECT_LIFECYCLE.md](EFFECT_LIFECYCLE.md)), this is the third independent line of evidence for a real, structural expiry effect in India.

**3. "Sell in May" works almost everywhere except India.** All 28 other markets have higher winter returns, in both halves of the sample, and in 26 of 34 years for a world portfolio. India shows nothing (+0.09% a month, matching the repo's earlier finding). One reading: the global effect may be tied to Northern-Hemisphere vacation and fund calendars (the literature's leading explanations); India's fiscal year (Apr–Mar), its monsoon-driven economy and its own festive season run on a different clock.

## Bottom line

- **Turn of month:** real, global, and fading everywhere.
- **Halloween:** real and global, but not in India.
- **Expiry:** India's post-expiry day is the opposite of the world pattern, which makes it the most distinctively Indian effect in the repo.
- **Kitchin cycle:** no special ~3.4-year global rhythm in market phase; markets are simply correlated at all horizons.
