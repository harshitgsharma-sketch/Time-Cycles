# Why frozen verdicts changed

Each time `golden_verdicts.json` is rebuilt and a frozen call moves, the change and its reason go here.

## 29 Dec 2026: data refresh (Group A, A2)

The fixture was rebuilt from a cache refreshed with the new sources:
- Shiller from shillerdata.com;
- OECD industrial production from the SDMX API;
- the World Bank commodity file from its current link;
- prices up to 28 Dec 2026.

| Call | Before | After | Why |
|---|---|---|---|
| `a10_nature` › `a10-enso-farm` (El Niño moves farm prices) | not supported (p 0.06, adjusted 0.29) | mixed (p 0.04, adjusted 0.19) | The World Bank agriculture index now runs through 2025, adding one more year. The raw p dips under 0.05; after correcting for the five link tests it is still far from significant. |
| `fade_check` (new study, T8) | — | expiry, Halloween and VIX crush: fading; vol days and CAPE: steady | New calls, frozen for the first time. |

Every other area status, claim verdict and study call is unchanged.
