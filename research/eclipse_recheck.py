"""Re-check the eclipse tests after penumbral lunar eclipses were added to research/ephemeris.py (26 Dec 2026).

Before the fix, eclipses were flagged from the Moon's latitude at new/full moon, which missed 44 lunar eclipses in
1990-2032 (mostly penumbral). NIFTY_FINDINGS.md ran its eclipse tests on NSE's 1990- Nifty file, which is no longer on
disk, so this reruns the same nifty_deep.planets tests on the series that are: Sensex (1997-) and Nifty (Yahoo, 2007-),
once with the old eclipse list and once with the new one.

The old list is rebuilt here from the new file by dropping the lunar eclipses the old rule couldn't see
(Moon's latitude at full moon of 0.95 degrees or more), so no copy of the old file is needed.

    .venv/bin/python research/eclipse_recheck.py  -> research/out/eclipse_recheck.json
"""
import json
import math
import sys
from pathlib import Path

import ephem
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
import nifty_deep as ND  # noqa: E402
from cycles.sources import yahoo_daily  # noqa: E402

MARKETS = {"Sensex": ("^BSESN", "1997-07-01"), "Nifty (Yahoo)": ("^NSEI", "2007-09-17")}


def old_rule(ev: pd.DataFrame) -> pd.DataFrame:
    """The pre-fix list: lunar eclipses only where |Moon latitude| < 0.95 deg at the full moon."""
    ev = ev.copy()
    for i in ev.index[ev["detail"].fillna("").str.startswith("lunar eclipse")]:
        d = pd.Timestamp(ev.at[i, "date"])
        t = ephem.next_full_moon(ephem.Date((d - pd.Timedelta(days=1)).to_pydatetime()))
        lat = math.degrees(ephem.Ecliptic(ephem.Moon(t), epoch=t).lat)
        if abs(lat) >= 0.95:
            ev.at[i, "detail"] = ""
    return ev


def main():
    eph = pd.read_csv(ROOT / "data" / "ephemeris_daily.csv", index_col=0, parse_dates=True)
    new = pd.read_csv(ROOT / "research" / "out" / "planet_events.csv", parse_dates=["date"])
    lists = {"old": old_rule(new), "new": new}
    res = {"eclipses_1990_2032": {k: int(v["detail"].fillna("").str.contains("eclipse").sum()) for k, v in lists.items()}}
    for mk, (sym, start) in MARKETS.items():
        px = pd.DataFrame({"close": yahoo_daily(sym, start=start).dropna()})
        res[mk] = {"from": f"{px.index[0]:%Y-%m-%d}", "to": f"{px.index[-1]:%Y-%m-%d}"}
        for lab, ev in lists.items():
            ND.RNG = np.random.default_rng(1)
            r = ND.planets(px, eph, ev, split=px.index[len(px) // 2])
            w = "Eclipse window (±3 days)"
            res[mk][lab] = {"returns_pct_per_year": r["returns"][w]["in_minus_out"], "returns_p": r["returns"][w]["p"],
                            "abs_move_diff_pct": r["volatility"][w]["in_minus_out"], "abs_move_p": r["volatility"][w]["p"],
                            "turns": r["turns"]["Eclipses"]}
    out = ROOT / "research" / "out" / "eclipse_recheck.json"
    out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
