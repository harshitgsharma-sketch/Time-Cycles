"""Daily history for individual NSE stocks from Yahoo Finance's public chart endpoint.

Saves data/stocks/<SYMBOL>.csv with close, high and low (split/bonus adjusted) and adjclose (also dividend adjusted).

    .venv/bin/python research/fetch_stocks.py
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "data" / "stocks"
STOCKS = {
    "CASTROLIND.NS": "Castrol India",
    "GULFOILLUB.NS": "Gulf Oil Lubricants",
    "SYMPHONY.NS": "Symphony",
    "ARE&M.NS": "Amara Raja Energy & Mobility",
    "DCBBANK.NS": "DCB Bank",
}


def fetch(symbol, start="1990-01-01"):
    p1, p2 = int(pd.Timestamp(start).timestamp()), int(time.time())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
           f"?period1={p1}&period2={p2}&interval=1d&events=div%2Csplit")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        res = json.load(resp)["chart"]["result"][0]
    tz = res["meta"].get("exchangeTimezoneName", "Asia/Kolkata")
    idx = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(tz).tz_localize(None).normalize()
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame({"close": q["close"], "high": q.get("high"), "low": q.get("low"), "volume": q.get("volume"),
                       "adjclose": res["indicators"].get("adjclose", [{}])[0].get("adjclose")}, index=idx)
    df.index.name = "date"
    df = df.dropna(subset=["close"])
    df = df[~df.index.duplicated(keep="last")].sort_index()
    splits = res.get("events", {}).get("splits", {})
    sp = [(pd.Timestamp(int(v["date"]), unit="s").strftime("%Y-%m-%d"), v.get("splitRatio")) for v in splits.values()]
    return df, sorted(sp)


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    for sym, name in STOCKS.items():
        df, sp = fetch(sym)
        df.to_csv(DEST / f"{sym.replace('&', 'and')}.csv")
        print(f"{name:30s} {sym:15s} {df.index[0]:%Y-%m-%d} .. {df.index[-1]:%Y-%m-%d}  {len(df):5d} days  splits/bonus: {sp}")
        time.sleep(1)
