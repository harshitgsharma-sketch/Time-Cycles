# The sealed forward ledger

*Started 17 Dec 2026. Idea #1 in [PREREGISTRATION.md](PREREGISTRATION.md). Code: [`ledger.py`](ledger.py); the record: [`ledger/predictions.jsonl`](ledger/predictions.jsonl); page: `dashboard/ledger.html`.*

Every backtest in this repo was run by someone who could already see the answer. The ledger is the cure: predictions are written down **before** the dates they cover, then scored.

## How it stays honest

- **Append-only and chained.** Each line stores the SHA-256 of the line before it. Change or delete an old prediction and every later hash stops matching. The page recomputes the whole chain in your browser.
- **The first line holds the hash of the pre-registration**, as it stood before any of the December 2026 tests were run. Deviations were added below that text, so check the first 164 lines: `head -164 research/PREREGISTRATION.md | shasum -a 256` must give `2e43a03d…d7114c`.
- **What it can't do:** someone with write access could rebuild the whole chain. Pushing to GitHub after each issue is what pins the date, because others can then hold a copy.

## What it predicts

| Signal | Why it's here |
|---|---|
| Day after monthly expiry | The one India-specific effect that survived a correction across 22 claims ([CYCLE_COURT.md](CYCLE_COURT.md)), but it was found by exploring |
| Expiry to the 3rd trading day of the next month | The repo's strongest timing window ([EXPIRY_EXPERIMENT.md](EXPIRY_EXPERIMENT.md)) |
| Turn of the month | Global, and fading ([EFFECT_LIFECYCLE.md](EFFECT_LIFECYCLE.md)). Will it keep fading? |
| Bigger moves on Fed, Budget and US-expiry days | From [VOL_CALENDAR.md](VOL_CALENDAR.md). Size only, not direction |
| Diwali window | It passed the Cycle Court when it wasn't expected to. Issued each autumn |
| **Control:** a random 4-day window each month | Should show no skill. If it starts looking good, that's what luck looks like |

Each prediction carries a probability: the signal's past hit rate, pulled toward the base rate as if 20 more ordinary cases had been seen. It's scored on hit rate, on **Brier score against the base rate** (lower is better), and on return against the same number of ordinary days.

## Running it

```bash
.venv/bin/python research/ledger.py resolve   # score what has matured
.venv/bin/python research/ledger.py issue     # add the next 45 days
.venv/bin/python research/ledger.py verify    # check the chain
```

Once a month is enough. **Be patient:** with monthly signals at about a 60% hit rate, it takes around 160 calls to separate 60% from a coin flip ([FAKE_GURUS.md](FAKE_GURUS.md)), and more against a 53–56% base rate. One year will not settle anything.

Union Budget and RBI days enter the ledger when their dates are within 45 days and in the storm calendar (`vol_calendar.py`).
