"""Decode the compact export of niftyindices.com data (made in the browser, see research/README.md)
into data/nse/nifty50_daily.csv, checking each series against the browser's checksum.

Format: each record is <day delta><value delta>, each a zig-zag integer in base 32 whose last digit
comes from a separate alphabet (so no separators are needed). Values are in hundredths; '~' = missing.
"""
import sys
from pathlib import Path

import pandas as pd

C = "0123456789abcdefghijklmnopqrstuv"
T = "ABCDEFGHIJKLMNOPQRSTUVWXYZ!#$%&*"
ROOT = Path(__file__).resolve().parents[1]
CHECKS = {"close": "8852:6057997192", "pe": "335:699107", "pb": "335:120366", "dy": "335:46572", "tri": "330:397453436"}


def _ints(s):
    i = 0
    while i < len(s):
        if s[i] == "~":
            yield None
            i += 1
            continue
        z = 0
        while s[i] in C:
            z = z * 32 + C.index(s[i])
            i += 1
        z = z * 32 + T.index(s[i])
        i += 1
        yield (z // 2) if z % 2 == 0 else -(z + 1) // 2


def decode(s):
    it = _ints(s)
    rows, day, val = [], None, 0
    for dd in it:
        day = dd if day is None else day + dd
        v = next(it)
        if v is not None:
            val += v
        rows.append((pd.Timestamp("1970-01-01") + pd.Timedelta(days=day), None if v is None else val))
    return rows


def main(paths):
    series = {}
    for p in paths:
        for line in Path(p).read_text().split():
            k, s = line.split("=", 1)
            series[k] = series.get(k, "") + s
    out = {}
    ok = True
    for k, s in series.items():
        rows = decode(s)
        vals = [v for _, v in rows if v is not None]
        ck = f"{len(vals)}:{sum(vals)}"
        good = ck == CHECKS.get(k)
        ok &= good
        print(f"{k}: {len(rows)} rows {rows[0][0]:%Y-%m-%d}..{rows[-1][0]:%Y-%m-%d} checksum {'OK' if good else 'MISMATCH ' + ck}")
        out[k] = pd.Series({d: (v / 100 if v is not None else None) for d, v in rows}, dtype=float)
    if not ok:
        sys.exit("checksum mismatch: not writing")
    return out


if __name__ == "__main__":
    out = main(sys.argv[1:])
    dest = ROOT / "data" / "nse"
    if "close" in out:
        out["close"].rename("close").rename_axis("date").to_frame().to_csv(dest / "nifty50_close_daily.csv")
    m = pd.DataFrame({k: v for k, v in out.items() if k != "close"})
    if len(m.columns):
        m.rename_axis("date").to_csv(dest / "nifty50_monthly_valuation.csv")
    print("written")
