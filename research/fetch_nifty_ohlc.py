"""Nifty 50 daily open/high/low/close from Yahoo Finance (^NSEI, from Sep 2007), for the overnight vs daytime split.

NSE's close-only file (data/nse/nifty50_close_daily.csv) stays the main price series; this file only supplies opens.

    .venv/bin/python research/fetch_nifty_ohlc.py   -> data/nse/nifty50_ohlc_yahoo.csv
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles import provenance  # noqa: E402


def main():
    p1, p2 = int(pd.Timestamp("2007-01-01").timestamp()), int(time.time())
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/%5ENSEI?period1={p1}&period2={p2}&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        res = json.load(resp)["chart"]["result"][0]
    idx = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("Asia/Kolkata").tz_localize(None).normalize()
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=idx).dropna()
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df.index.name = "date"
    df.round(2).to_csv(ROOT / "data" / "nse" / "nifty50_ohlc_yahoo.csv")
    provenance.record(ROOT / "data" / "nse" / "nifty50_ohlc_yahoo.csv", url)
    print(f"{df.index[0]:%Y-%m-%d} .. {df.index[-1]:%Y-%m-%d}  {len(df)} days")


if __name__ == "__main__":
    main()
