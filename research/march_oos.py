"""Out-of-sample check of the "March low, April rebound" pattern found in research/seasons_turns.py.

The pattern was spotted in the Nifty, Castrol, Gulf Oil, Amara Raja and DCB Bank. Here it is tested on 20 other
mid-sized NSE stocks chosen BEFORE looking at their data (list below, fixed in advance), from 2008 on:
  1. April minus March average monthly return, averaged across the 20 stocks
  2. mid-March weeks (ISO weeks 11–12) vs the rest
  3. share of stock-years whose yearly low fell in March, vs simulated paths with each stock's own moves
Null for 1–2: the dates of the whole panel are shuffled together (same shuffle for every stock), which keeps the
stocks' co-movement but breaks any link to the calendar. Each test is repeated without 2008 and 2020, in two eras
(2008–2016, 2017–2026), and on returns minus the Nifty's.

    .venv/bin/python research/march_oos.py   -> research/out/march_oos.json
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
from fetch_stocks import fetch  # noqa: E402

# Fixed in advance (written before any of these stocks' data was downloaded).
OOS = ["BATAINDIA.NS", "BERGEPAINT.NS", "CUMMINSIND.NS", "EXIDEIND.NS", "FINCABLES.NS", "KANSAINER.NS", "PAGEIND.NS", "RELAXO.NS",
       "SUPREMEIND.NS", "THERMAX.NS", "VOLTAS.NS", "WHIRLPOOL.NS", "BLUESTARCO.NS", "FEDERALBNK.NS", "KARURVYSYA.NS", "CUB.NS",
       "SOUTHBANK.NS", "GILLETTE.NS", "AKZOINDIA.NS", "HAVELLS.NS"]
START = "2008-01-01"
RNG = np.random.default_rng(53)
N = 5000
DEST = ROOT / "data" / "stocks_oos"


def clean_close(df):
    df = df[df.index >= START]
    c = df["close"]
    r = np.log(c).diff() * 100
    stale = df["volume"].fillna(0) <= 0
    bad = stale | stale.shift(1, fill_value=False) | (r.abs() > 40)
    r = r[~bad].dropna()
    return np.exp(r.cumsum() / 100), int(bad.sum())


def monthly(close):
    m = (np.log(close.resample("ME").last()).diff() * 100).dropna()
    return m.iloc[1:-1] if len(m) > 2 else m


def gap_stat(panel, months):
    """April minus March, averaged over stocks (each stock's own April and March means)."""
    mo = months
    apr = np.nanmean(np.where(mo[:, None] == 4, panel, np.nan), axis=0)
    mar = np.nanmean(np.where(mo[:, None] == 3, panel, np.nan), axis=0)
    return float(np.nanmean(apr - mar)), float(np.nanmean(mar)), float(np.nanmean(apr))


def panel_test(P, label):
    vals = P.values
    months = P.index.month.values
    obs, mar, apr = gap_stat(vals, months)
    sims = np.array([gap_stat(vals[RNG.permutation(len(vals))], months)[0] for _ in range(N)])
    p = float((np.sum(sims >= obs) + 1) / (N + 1))  # one-sided: April above March, as found in-sample
    per = [(P.columns[j], round(float(np.nanmean(vals[months == 4, j]) - np.nanmean(vals[months == 3, j])), 2)) for j in range(vals.shape[1])]
    return {"label": label, "apr_minus_mar": round(obs, 2), "march": round(mar, 2), "april": round(apr, 2), "p_one_sided": round(p, 4),
            "stocks_april_above_march": int(sum(g > 0 for _, g in per)), "stocks": len(per), "per_stock": per}


def week_test(W, label):
    vals = W.values
    wk = np.minimum(W.index.isocalendar().week.values.astype(int), 52)
    lab = np.isin(wk, [11, 12])

    def st(v):
        return float(np.nanmean(np.nanmean(v[lab], axis=0) - np.nanmean(v[~lab], axis=0)))
    obs = st(vals)
    sims = np.array([st(vals[RNG.permutation(len(vals))]) for _ in range(N)])
    p = float((np.sum(sims <= obs) + 1) / (N + 1))  # one-sided: mid-March weaker
    return {"label": label, "w11_12_minus_rest": round(obs, 2), "p_one_sided": round(p, 4)}


def yearly_low_march(closes, n_paths=300):
    obs_hits = obs_n = 0
    exp_hits = 0.0
    for c in closes.values():
        lp = np.log(c)
        s = pd.Series(lp.values, index=c.index)
        yl = s.groupby(c.index.year).idxmin().iloc[1:-1]
        obs_hits += int((pd.DatetimeIndex(yl.values).month == 3).sum())
        obs_n += len(yl)
        lr = np.diff(lp.values)
        L, block = len(lr), 20
        hits = []
        for _ in range(n_paths):
            st = RNG.integers(0, L - block, size=int(np.ceil(L / block)))
            path = np.concatenate([[0.0], np.cumsum(np.concatenate([lr[k:k + block] for k in st])[:L])])
            y2 = pd.Series(path, index=c.index).groupby(c.index.year).idxmin().iloc[1:-1]
            hits.append((pd.DatetimeIndex(y2.values).month == 3).sum())
        exp_hits += float(np.mean(hits))
        c.attrs["sim_hits"] = hits
    # p: total hits across stocks in simulation (independent per stock: conservative, since real stocks co-move)
    sims = np.sum([np.array(c.attrs["sim_hits"]) for c in closes.values()], axis=0)
    p = float((np.sum(sims >= obs_hits) + 1) / (len(sims) + 1))
    return {"stock_years": obs_n, "march_lows": obs_hits, "expected": round(exp_hits, 1), "p_one_sided_if_independent": round(p, 4)}


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    closes, dropped = {}, {}
    for sym in OOS:
        f = DEST / f"{sym}.csv"
        if f.exists():
            df = pd.read_csv(f, index_col=0, parse_dates=True)
        else:
            try:
                df, _ = fetch(sym)
            except Exception as e:  # noqa: BLE001
                print("  skip", sym, e)
                continue
            df.to_csv(f)
            time.sleep(0.8)
        c, nb = clean_close(df)
        if len(c) < 2000:
            print("  skip (short)", sym, len(c))
            continue
        closes[sym], dropped[sym] = c, nb
    nifty = pd.read_csv(ROOT / "data" / "nse" / "nifty50_close_daily.csv", index_col=0, parse_dates=True)["close"]
    nm = monthly(nifty[nifty.index >= START])
    M = pd.DataFrame({s: monthly(c) for s, c in closes.items()})
    X = M.sub(nm.reindex(M.index), axis=0)
    wk = lambda c: (np.log(c.resample("W-FRI").last()).diff() * 100).dropna().iloc[1:-1]
    W = pd.DataFrame({s: wk(c) for s, c in closes.items()})
    res = {"stocks": list(closes), "start": START, "cleaning_dropped_days": dropped}
    no_crash = ~M.index.year.isin([2008, 2020])
    res["april_vs_march"] = [panel_test(M, "All years"), panel_test(M[no_crash], "Without 2008 and 2020"),
                             panel_test(M[M.index.year <= 2016], "2008–2016"), panel_test(M[M.index.year >= 2017], "2017–2026"),
                             panel_test(X, "Minus the Nifty (stock's own)")]
    res["nifty_same_period"] = {"march": round(float(nm[nm.index.month == 3].mean()), 2), "april": round(float(nm[nm.index.month == 4].mean()), 2)}
    res["mid_march_weeks"] = [week_test(W, "All years"), week_test(W[~W.index.year.isin([2008, 2020])], "Without 2008 and 2020")]
    res["yearly_low_in_march"] = yearly_low_march(closes)
    # Which years carry it: April minus March averaged across stocks, and how many stocks made their yearly low in March.
    mar = M[M.index.month == 3].mean(axis=1)
    apr = M[M.index.month == 4].mean(axis=1)
    by_year = pd.Series(apr.values - mar.values, index=apr.index.year)
    res["by_year"] = {int(y): round(float(v), 1) for y, v in by_year.items()}
    res["by_year_median"] = round(float(by_year.median()), 1)
    lows = {}
    for s, c in closes.items():
        yl = pd.Series(np.log(c).values, index=c.index).groupby(c.index.year).idxmin().iloc[1:-1]
        for y, d in yl.items():
            if d.month == 3:
                lows[int(y)] = lows.get(int(y), 0) + 1
    res["march_lows_by_year"] = dict(sorted(lows.items()))
    (ROOT / "research" / "out" / "march_oos.json").write_text(json.dumps(res, indent=1))
    print("stocks used:", len(closes), list(closes))
    for t in res["april_vs_march"]:
        print(f"  {t['label']:30s} Mar {t['march']:+.2f}  Apr {t['april']:+.2f}  Apr−Mar {t['apr_minus_mar']:+.2f}  p {t['p_one_sided']}  stocks Apr>Mar {t['stocks_april_above_march']}/{t['stocks']}")
    print("  Nifty same span:", res["nifty_same_period"])
    for t in res["mid_march_weeks"]:
        print(f"  weeks 11–12 {t['label']:24s} {t['w11_12_minus_rest']:+.2f} p {t['p_one_sided']}")
    print("  yearly low in March:", res["yearly_low_in_march"])


if __name__ == "__main__":
    main()
