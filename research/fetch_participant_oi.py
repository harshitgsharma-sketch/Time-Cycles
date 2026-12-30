"""Download NSE's daily participant-wise open interest (equity derivatives) into one CSV.

NSE publishes one small file per trading day (from Jan 2012) splitting open interest by Client, DII, FII and Pro:
  https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_DDMMYYYY.csv
Trading days come from the Nifty's own daily history. Dates already in the CSV are skipped, so reruns only add new days.

    .venv/bin/python research/fetch_participant_oi.py     -> data/nse_participant_oi.csv (long format: date, party, columns)
"""
from __future__ import annotations

import io
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles import provenance  # noqa: E402
from cycles.sources import yahoo_daily  # noqa: E402

OUT = ROOT / "data" / "nse_participant_oi.csv"
URL = "https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_{}.csv"
UA = {"User-Agent": "Mozilla/5.0"}
COLS = ["fut_idx_long", "fut_idx_short", "fut_stk_long", "fut_stk_short", "opt_idx_call_long", "opt_idx_put_long",
        "opt_idx_call_short", "opt_idx_put_short", "opt_stk_call_long", "opt_stk_put_long", "opt_stk_call_short",
        "opt_stk_put_short", "total_long", "total_short"]


def fetch(day: pd.Timestamp) -> pd.DataFrame | None:
    url = URL.format(day.strftime("%d%m%Y"))
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                raw = r.read().decode("utf-8", "replace")
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 + 3 * attempt)
        except Exception:
            time.sleep(2 + 3 * attempt)
    else:
        return None
    lines = [ln for ln in raw.splitlines() if ln.split(",")[0].strip().strip('"') in ("Client", "DII", "FII", "Pro")]
    if len(lines) != 4:
        return None
    df = pd.read_csv(io.StringIO("\n".join(lines)), header=None)
    df = df.iloc[:, : 1 + len(COLS)]
    df.columns = ["party"] + COLS
    df["party"] = df["party"].str.strip().str.strip('"')
    df.insert(0, "date", day.strftime("%Y-%m-%d"))
    return df


def main() -> None:
    days = yahoo_daily("^NSEI", start="2011-12-01").index
    days = days[days >= "2012-01-01"]
    have = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame(columns=["date", "party"] + COLS)
    todo = [d for d in days if d.strftime("%Y-%m-%d") not in set(have["date"])]
    print(f"{len(days)} trading days, {len(todo)} to fetch", flush=True)
    got, miss = [], []

    def job(d):
        time.sleep(0.15)
        return d, fetch(d)

    with ThreadPoolExecutor(4) as ex:
        for k, (d, df) in enumerate(ex.map(job, todo), 1):
            (got.append(df) if df is not None else miss.append(d.strftime("%Y-%m-%d")))
            if k % 250 == 0:
                print(f"  {k}/{len(todo)}  missing so far {len(miss)}", flush=True)
                if got:  # checkpoint
                    pd.concat([have, *got]).sort_values(["date", "party"]).to_csv(OUT, index=False)
    out = pd.concat([have, *got]).drop_duplicates(["date", "party"]).sort_values(["date", "party"])
    out.to_csv(OUT, index=False)
    provenance.record(OUT, URL.format("<ddmmyyyy>"))
    print(f"saved {out['date'].nunique()} days to {OUT}; {len(miss)} days had no file: {miss[:15]}")


if __name__ == "__main__":
    main()
