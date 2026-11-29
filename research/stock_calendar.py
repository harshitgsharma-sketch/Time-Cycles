"""Calendar cycles (week, month, quarter, year) for individual NSE stocks, the same tests as the Nifty
calendar study (research/nifty_calendar.py), plus one extra question per event: is it the stock, or
just the market? That is answered by repeating the return tests on the stock's return minus the Nifty's.

Data: data/stocks/*.csv from research/fetch_stocks.py (Yahoo Finance, split/bonus adjusted closes).
Cleaning (documented in the output):
  - Castrol India: Yahoo repeats one stale price with zero volume from Mar 2003 to Aug 2007, then glitches;
    the series starts 16 Aug 2007.
  - Days with zero volume are stale quotes: their return and the next day's are dropped.
  - Single-day moves beyond ±40% are corporate-action artefacts (Amara Raja's 5:1 split, misdated by Yahoo)
    and are dropped. NSE circuit limits keep real daily moves within ±20%.
Eras: each stock's history is split in two at the year nearest its midpoint.

    .venv/bin/python research/stock_calendar.py   -> research/out/stocks_calendar.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import nifty_calendar as nc  # noqa: E402
from fetch_stocks import STOCKS  # noqa: E402

nc.N = 1000
STARTS = {"CASTROLIND.NS": "2007-08-16"}
SECTOR = {"CASTROLIND.NS": "Lubricants", "GULFOILLUB.NS": "Lubricants", "SYMPHONY.NS": "Air coolers (consumer durables)",
          "ARE&M.NS": "Batteries (auto ancillary)", "DCBBANK.NS": "Private bank"}


def load_stock(sym):
    d = pd.read_csv(ROOT / "data" / "stocks" / f"{sym.replace('&', 'and')}.csv", index_col=0, parse_dates=True)
    if sym in STARTS:
        d = d[d.index >= STARTS[sym]]
    c = d["close"]
    r = np.log(c).diff() * 100
    stale = d["volume"].fillna(0) <= 0
    drop = stale | stale.shift(1, fill_value=False)
    artefact = r.abs() > 40
    notes = {"stale_days_dropped": int(drop.sum()), "artefact_days_dropped": [f"{x:%Y-%m-%d}" for x in r.index[artefact]]}
    r = r[~(drop | artefact)].dropna()
    return c, r, d, notes


def eras_for(r):
    mid = r.index[0] + (r.index[-1] - r.index[0]) / 2
    cut = pd.Timestamp(int(round(mid.year + mid.dayofyear / 365.25)), 1, 1)
    a, b = f"{r.index[0].year}–{cut.year - 1}", f"{cut.year}–{r.index[-1].year}"
    return {a: (f"{r.index[0]:%Y-%m-%d}", f"{cut - pd.Timedelta(days=1):%Y-%m-%d}"), b: (f"{cut:%Y-%m-%d}", f"{r.index[-1]:%Y-%m-%d}")}


def basics(c, r, nifty_r):
    j = pd.concat([r.rename("s"), nifty_r.rename("n")], axis=1).dropna()
    beta = float(np.cov(j.s, j.n)[0, 1] / j.n.var())
    yrs = (c.index[-1] - c.index[0]).days / 365.25
    dd = float((c / c.cummax() - 1).min() * 100)
    nc_ = np.exp(nifty_r[nifty_r.index >= c.index[0]].sum() / 100)
    return {"start": f"{c.index[0]:%Y-%m-%d}", "end": f"{c.index[-1]:%Y-%m-%d}", "days": int(len(r)), "years": round(yrs, 1),
            "cagr_pct": round(float((np.exp(r.sum() / 100)) ** (1 / yrs) - 1) * 100, 1),
            "nifty_cagr_pct": round(float(nc_ ** (1 / yrs) - 1) * 100, 1),
            "daily_vol_pct": round(float(r.std()), 2), "nifty_daily_vol_pct": round(float(j.n.std()), 2),
            "beta": round(beta, 2), "corr_with_nifty": round(float(j.s.corr(j.n)), 2), "max_drawdown_pct": round(dd, 1),
            "last_close": round(float(c.iloc[-1]), 2)}


def strip(t):
    """Keep only what the dashboard needs from an excess-return test."""
    return {"returns": t["returns"]}


def main():
    nifty = pd.read_csv(ROOT / "data" / "nse" / "nifty50_close_daily.csv", index_col=0, parse_dates=True)["close"]
    nifty_r = np.log(nifty).diff().dropna() * 100
    out = {}
    for sym, name in STOCKS.items():
        c, r, d, notes = load_stock(sym)
        eras = eras_for(r)
        nc.HALVES = eras
        res = {"symbol": sym, "name": name, "sector": SECTOR[sym], "eras": list(eras), "cleaning": notes, "basics": basics(c, r, nifty_r)}
        sh = nc.shapes(r)
        for what in ("returns", "volatility"):
            adj = nc.holm([t[what]["p"] for _, t in sh])
            for (_, t), a in zip(sh, adj):
                t[what]["p_adj"] = round(float(a), 4)
        res["shapes"] = {k: t for k, t in sh}
        res["events"], res["expiry_info"] = nc.events(r, c)
        # Same tests on the stock's return minus the Nifty's: does the pattern belong to the stock?
        ex = (r - nifty_r.reindex(r.index)).dropna()
        ev_x, _ = nc.events(ex, c)
        res["events_excess"] = {k: [strip(t) for t in rows] for k, rows in ev_x.items()}
        sh_x = nc.shapes(ex)
        adj = nc.holm([t["returns"]["p"] for _, t in sh_x])
        for (_, t), a in zip(sh_x, adj):
            t["returns"]["p_adj"] = round(float(a), 4)
        res["shapes_excess"] = {k: strip(t) for k, t in sh_x}
        a_, b_ = list(eras.items())
        res["yearly"] = nc.yearly(c, eras={a_[0]: a_[1], b_[0]: b_[1], "All years": (a_[1][0], b_[1][1])})
        out[sym] = res
        hits = [(k, t["name"], w, t[w]["p_adj"]) for k, rows in res["events"].items() for t in rows for w in ("returns", "volatility") if t[w]["p_adj"] < 0.05]
        sh_hits = [(k, w, t[w]["p_adj"]) for k, t in res["shapes"].items() for w in ("returns", "volatility") if t[w]["p_adj"] < 0.05]
        print(f"\n{name} ({sym}) {res['basics']['start']}..{res['basics']['end']} eras {list(eras)} cleaning {notes}")
        print("  basics", res["basics"])
        print("  shapes passing:", sh_hits)
        for h in hits:
            print("  event passing:", h)
        xh = [(k, rows[i]["returns"]["p_adj"], res["events"][k][i]["name"]) for k, rows in res["events_excess"].items() for i in range(len(rows)) if rows[i]["returns"]["p_adj"] < 0.05]
        print("  excess-return events passing:", xh)
    nc.OUT.mkdir(parents=True, exist_ok=True)
    (nc.OUT / "stocks_calendar.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
