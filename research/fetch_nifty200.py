"""Download daily prices and volume for the current Nifty 200 (Yahoo) -> data/stocks_<field>.parquet-like CSVs.

    .venv/bin/python research/fetch_nifty200.py
"""
from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402


def one(sym: str):
    for k in range(3):
        try:
            return sym, lab.ohlcv(f"{sym}.NS", "2009-06-01", max_age_h=24 * 14)
        except Exception as e:
            err = e
            time.sleep(2 + 3 * k)
    print("failed", sym, err)
    return sym, None


def panel() -> dict[str, pd.DataFrame]:
    lst = pd.read_csv(lab.DATA / "nifty200.csv")
    with ThreadPoolExecutor(4) as ex:
        got = {s: d for s, d in ex.map(one, lst["Symbol"]) if d is not None}
    out = {f: pd.DataFrame({s: d[f] for s, d in got.items()}).sort_index() for f in ("open", "high", "low", "close", "volume")}
    out["industry"] = lst.set_index("Symbol")["Industry"]
    return out


if __name__ == "__main__":
    p = panel()
    print(p["close"].shape, p["close"].notna().sum().describe())
