"""Download and cache daily index closes from Yahoo Finance's public chart endpoint."""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

from . import provenance

MARKETS = {
    "nifty": {"symbol": "^NSEI", "name": "Nifty 50"},
    "spx": {"symbol": "^GSPC", "name": "S&P 500"},
}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CACHE_MAX_AGE = 12 * 3600  # seconds


def fetch_daily(symbol: str, start: str = "2000-01-01", refresh: bool = False) -> pd.Series:
    """Daily closes for `symbol` since `start`, cached as CSV in data/."""
    DATA_DIR.mkdir(exist_ok=True)
    safe = symbol.strip("^").lower().replace("=", "_").replace(".", "_")
    cache = DATA_DIR / f"{safe}_{start[:4]}_daily.csv"
    if cache.exists() and not refresh and time.time() - cache.stat().st_mtime < CACHE_MAX_AGE:
        provenance.note_read(cache)
        return pd.read_csv(cache, parse_dates=["date"], index_col="date")["close"]

    p1 = int(pd.Timestamp(start).timestamp())
    p2 = int(time.time())
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{urllib.parse.quote(symbol)}?period1={p1}&period2={p2}&interval=1d"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)

    result = payload["chart"]["result"][0]
    tz = result["meta"].get("exchangeTimezoneName", "UTC")
    dates = (
        pd.to_datetime(result["timestamp"], unit="s", utc=True)
        .tz_convert(tz)
        .tz_localize(None)
        .normalize()
    )
    close = pd.Series(result["indicators"]["quote"][0]["close"], index=dates, name="close", dtype=float)
    close.index.name = "date"
    close = close.dropna()
    close = close[~close.index.duplicated(keep="last")].sort_index()
    close.to_frame().to_csv(cache)
    provenance.record(cache, url)
    return close
