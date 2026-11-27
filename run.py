"""Refresh data, run the cycle analysis and write dashboard/data.js.

Usage:  .venv/bin/python run.py [--refresh]
"""
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

from cycles.analysis import analyze
from cycles.data import MARKETS, fetch_daily

OUT = Path(__file__).resolve().parent / "dashboard" / "data.js"


def _clean(o):
    if isinstance(o, float):
        return None if not math.isfinite(o) else round(o, 6)
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_clean(v) for v in o]
    return o


def main():
    refresh = "--refresh" in sys.argv
    out = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "markets": {}}
    for key, m in MARKETS.items():
        close = fetch_daily(m["symbol"], refresh=refresh)
        res = analyze(close, m["name"])
        out["markets"][key] = res
        sig = ", ".join(f"{p['period']:.0f}w" for p in res["peaks"]) or "none"
        bt = res["backtest"]
        bt_txt = f"hit {bt['hit_rate']:.0%} vs random {bt['random_hit_rate']:.0%} (p={bt['p_value']:.2f})" if bt else "n/a"
        print(f"{m['name']:9s} {res['start']} → {res['as_of']}  {res['weeks']} wks | "
              f"cycles: {sig} ({'beat noise' if res['peaks_significant'] else 'NOT above noise'}) | test: {bt_txt}")
    OUT.write_text("window.CYCLE_DATA = " + json.dumps(_clean(out), separators=(",", ":")) + ";\n")
    print(f"wrote {OUT.relative_to(Path.cwd()) if OUT.is_relative_to(Path.cwd()) else OUT}")


if __name__ == "__main__":
    main()
