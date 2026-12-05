"""Quick tests of three cycle claims from global cycle creators (see research/CREATOR_CYCLES.md).

  1. Oil leads stocks by 10 years      [Tom McClellan]   crude oil's path shows up in the DJIA/S&P ~10 years later
                                                          (lag 9.5-10.5 years). Statistic: correlation of 12-month
                                                          log change in oil at t-L with the S&P's at t, for every L
                                                          from 0 to 15 years. Null: phase-randomised oil (same
                                                          spectrum and autocorrelation, random timing), 2,000 paths.
  2. Economic Confidence Model dates   [Martin Armstrong] turning points every 8.6 years (3,141 days) from 1985.65,
                                                          with quarter-cycle points every 2.15 years. Statistics:
                                                          a 3-month swing high/low within +-1 month of the date, and
                                                          the size of the next 3-month move. Null: the same number
                                                          of dates shifted by a random offset (keeps the spacing),
                                                          10,000 draws.
  3. Midterm-year low                  [Benjamin Cowen]   US midterm years are weak into Q3/Q4, then the 12 months
                                                          from 30 Sep of the midterm year are strong. Null: shuffle
                                                          which years are "midterm", 20,000 draws.

Data: Shiller monthly S&P (1871-2023) extended with Yahoo ^GSPC; Yahoo ^GSPC daily from 1950 and ^NSEI daily from
2007; World Bank crude oil average, monthly from 1960.

    .venv/bin/python research/creator_cycles.py     -> research/out/creator_cycles.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles import sources as S  # noqa: E402

RNG = np.random.default_rng(2026)
OUT = ROOT / "research" / "out" / "creator_cycles.json"


# ------------------------------------------------------------------ data

def sp_monthly() -> pd.Series:
    sh = S.shiller_monthly()["price"].dropna()
    y = S.yahoo_daily("^GSPC", start="1950-01-01").resample("MS").mean()  # Shiller uses monthly averages
    y = y[y.index > sh.index[-1]]
    return pd.concat([sh, y]).sort_index()


def oil_monthly() -> pd.Series:
    S.pinksheet_indices()  # makes sure the workbook is cached
    d = pd.read_excel(S.DATA_DIR / "wb_pinksheet.xlsx", sheet_name="Monthly Prices", header=None)
    body = d[d[0].astype(str).str.match(r"^\d{4}M\d{2}$")]
    s = pd.Series(pd.to_numeric(body[1], errors="coerce").values,
                  index=pd.to_datetime(body[0].str.replace("M", "-") + "-01"), name="oil").dropna()
    return s


# ------------------------------------------------------------------ 1. oil leads stocks by 10 years

def phase_randomise(x: np.ndarray, n: int) -> np.ndarray:
    f = np.fft.rfft(x - x.mean())
    ph = RNG.uniform(0, 2 * np.pi, (n, len(f)))
    ph[:, 0] = 0
    if len(x) % 2 == 0:
        ph[:, -1] = 0
    return np.fft.irfft(np.abs(f) * np.exp(1j * ph), n=len(x)) + x.mean()


def lag_profile(oil_chg: np.ndarray, sp_chg: pd.Series, oil_idx: pd.DatetimeIndex, lags) -> np.ndarray:
    o = pd.Series(oil_chg, index=oil_idx)
    out = []
    for L in lags:
        sh = o.copy()
        sh.index = sh.index + pd.DateOffset(months=L)
        j = pd.concat([sh, sp_chg], axis=1, join="inner").dropna()
        out.append(np.corrcoef(j.iloc[:, 0], j.iloc[:, 1])[0, 1] if len(j) > 60 else np.nan)
    return np.array(out)


def test_oil(sp: pd.Series, oil: pd.Series, n_null: int = 2000) -> dict:
    lo = np.log(oil)
    oil_chg = (lo - lo.shift(12)).dropna()
    lsp = np.log(sp)
    sp_chg = (lsp - lsp.shift(12)).dropna()
    lags = list(range(0, 181, 3))
    real = lag_profile(oil_chg.values, sp_chg, oil_chg.index, lags)
    i120 = lags.index(120)
    win = [i for i, L in enumerate(lags) if 114 <= L <= 126]
    # null: phase-randomise the oil *level* (log), then take 12-month changes, so the smoothness is kept
    sims = phase_randomise(lo.values, n_null)
    null_120, null_win, null_any = [], [], []
    for k in range(n_null):
        s = pd.Series(sims[k], index=lo.index)
        ch = (s - s.shift(12)).dropna()
        prof = lag_profile(ch.values, sp_chg, ch.index, [lags[i] for i in win])
        null_win.append(np.nanmax(prof))
        null_120.append(prof[win.index(i120)])
        if k < 300:  # look-elsewhere: best positive correlation at any lag 0-15 years (slower, fewer draws)
            null_any.append(np.nanmax(lag_profile(ch.values, sp_chg, ch.index, lags)))
    best_i = int(np.nanargmax(real))
    # stability: the 10-year correlation in two halves of the stock sample it covers
    o = oil_chg.copy()
    o.index = o.index + pd.DateOffset(months=120)
    j = pd.concat([o, sp_chg], axis=1, join="inner").dropna()
    mid = j.index[len(j) // 2]
    halves = {f"{a.index[0]:%Y}-{a.index[-1]:%Y}": round(float(np.corrcoef(a.iloc[:, 0], a.iloc[:, 1])[0, 1]), 3)
              for a in (j[j.index < mid], j[j.index >= mid])}
    # what it says now: oil's 12-month change 10 years ago, for the next 12 months
    nxt = oil_chg[(oil_chg.index >= pd.Timestamp("2015-12-01")) & (oil_chg.index <= pd.Timestamp("2016-12-01"))]
    return {
        "oil_sample": f"{oil.index[0]:%Y-%m} to {oil.index[-1]:%Y-%m}",
        "stock_months_at_lag_120": len(j),
        "corr_at_10y": round(float(real[i120]), 3),
        "p_at_10y": round(float(np.mean(np.array(null_120) >= real[i120])), 3),
        "best_in_9.5_10.5y": round(float(np.nanmax(real[win])), 3),
        "p_best_in_window": round(float(np.mean(np.array(null_win) >= np.nanmax(real[win]))), 3),
        "best_lag_any_months": lags[best_i], "best_corr_any": round(float(real[best_i]), 3),
        "p_best_any_lag": round(float(np.mean(np.array(null_any) >= real[best_i])), 3),
        "profile": {str(L): round(float(c), 3) for L, c in zip(lags, real)},
        "halves_at_10y": halves,
        "oil_12m_change_10y_ago_latest": {f"{d:%Y-%m}": round(float(v), 3) for d, v in nxt.iloc[::3].items()},
    }


# ------------------------------------------------------------------ 2. Armstrong ECM dates

def ecm_dates(start=1985.65, end=2026.95, step=8.6 / 4) -> list[pd.Timestamp]:
    out, t = [], start
    while t <= end:
        y = int(np.floor(t))
        out.append(pd.Timestamp(y, 1, 1) + pd.Timedelta(days=round((t - y) * 365.25)))
        t += step
    return out


def swing_turns(px: pd.Series, half: int = 63) -> np.ndarray:
    """1 where the close is the highest or lowest of the +-`half`-day window (a 3-month swing turn)."""
    v = px.values
    hi = pd.Series(v).rolling(2 * half + 1, center=True).max().values
    lo = pd.Series(v).rolling(2 * half + 1, center=True).min().values
    return ((v == hi) | (v == lo)).astype(int)


def test_ecm(px: pd.Series, name: str, n_null: int = 10000) -> dict:
    px = px.dropna()
    turns = swing_turns(px)
    near = pd.Series(turns).rolling(43, center=True, min_periods=1).max().values  # turn within +-21 days
    lr = np.log(px.values)
    fwd = np.full(len(lr), np.nan)
    fwd[:-63] = np.abs(lr[63:] - lr[:-63])                                        # size of next 3-month move
    valid = np.arange(63, len(px) - 63)                                            # need full windows both sides
    idx = px.index
    dates = [d for d in ecm_dates() if idx[valid[0]] <= d <= idx[valid[-1]]]
    pos = np.searchsorted(idx, dates)
    hit, size = near[pos].mean(), np.nanmean(fwd[pos])
    span = valid[-1] - valid[0]
    gaps = pos - pos[0]
    nh, ns = np.empty(n_null), np.empty(n_null)
    for k in range(n_null):  # same spacing, random phase
        first = valid[0] + RNG.integers(0, span - gaps[-1] + 1)
        p = first + gaps
        nh[k], ns[k] = near[p].mean(), np.nanmean(fwd[p])
    base_size = np.nanmean(fwd[valid])
    return {
        "market": name, "dates": [f"{d:%Y-%m-%d}" for d in dates], "n": len(dates),
        "turn_within_1m": round(float(hit), 3), "base_rate": round(float(near[valid].mean()), 3),
        "p_turn": round(float(np.mean(nh >= hit)), 3),
        "next_3m_abs_move": round(float(size), 4), "all_days_abs_move": round(float(base_size), 4),
        "p_move": round(float(np.mean(ns >= size)), 3),
        "major_only": {f"{d:%Y-%m-%d}": int(near[np.searchsorted(idx, d)]) for d in dates
                       if abs(((d.year + d.dayofyear / 365.25) - 1985.65) / 4.3 - round(((d.year + d.dayofyear / 365.25) - 1985.65) / 4.3)) < 0.05},
    }


# ------------------------------------------------------------------ 3. Cowen midterm-year low

def test_midterm(sp: pd.Series, n_null: int = 20000) -> dict:
    m = sp.resample("MS").last()
    rows = []
    for y in range(1872, m.index[-1].year):
        a, b = pd.Timestamp(y, 9, 1), pd.Timestamp(y + 1, 9, 1)        # Sep average -> next Sep average (Shiller)
        j0, j1 = pd.Timestamp(y, 1, 1), pd.Timestamp(y, 9, 1)
        if b in m.index and a in m.index and j0 in m.index:
            rows.append({"year": y, "fwd12": m[b] / m[a] - 1, "jan_sep": m[j1] / m[j0] - 1})
    d = pd.DataFrame(rows).set_index("year")
    mid = (d.index % 4 == 2)  # 1874 ... 2022 (US midterms; the presidential cycle anchors 1872 as an election year)
    out = {}
    for col in ("fwd12", "jan_sep"):
        x = d[col].values
        gap = x[mid].mean() - x[~mid].mean()
        null = np.empty(n_null)
        for k in range(n_null):
            sh = RNG.permutation(mid)
            null[k] = x[sh].mean() - x[~sh].mean()
        claim_up = col == "fwd12"
        p = np.mean(null >= gap) if claim_up else np.mean(null <= gap)
        halves = {}
        for lab, sel in (("1872-1949", d.index < 1950), ("1950-now", d.index >= 1950)):
            xs, ms = x[sel], mid[sel]
            halves[lab] = {"midterm": round(float(xs[ms].mean()), 4), "other": round(float(xs[~ms].mean()), 4),
                           "midterm_up_share": round(float((xs[ms] > 0).mean()), 2), "n_mid": int(ms.sum())}
        out[col] = {"midterm_mean": round(float(x[mid].mean()), 4), "other_mean": round(float(x[~mid].mean()), 4),
                    "gap": round(float(gap), 4), "p_one_sided": round(float(p), 4), "n_mid": int(mid.sum()),
                    "midterm_up_share": round(float((x[mid] > 0).mean()), 2),
                    "other_up_share": round(float((x[~mid] > 0).mean()), 2), "halves": halves}
    return out


def nifty_after_us_midterm(nifty: pd.Series) -> dict:
    out = {}
    for y in (2010, 2014, 2018, 2022):
        a = nifty[:f"{y}-09-30"].iloc[-1]
        b = nifty[:f"{y + 1}-09-30"].iloc[-1]
        out[str(y)] = round(float(b / a - 1), 3)
    ann = nifty.resample("YE").last().pct_change().dropna()
    out["nifty_avg_12m_all_years"] = round(float(ann.mean()), 3)
    return out


def main() -> None:
    sp = sp_monthly()
    oil = oil_monthly()
    gspc = S.yahoo_daily("^GSPC", start="1950-01-01")
    nifty = S.yahoo_daily("^NSEI", start="2007-01-01")
    res = {
        "oil_10y_lead_sp500": test_oil(sp, oil),
        "ecm_sp500": test_ecm(gspc, "S&P 500 1950-"),
        "ecm_nifty": test_ecm(nifty, "Nifty 2007-"),
        "midterm_sp500": test_midterm(sp),
        "nifty_after_us_midterm": nifty_after_us_midterm(nifty),
    }
    OUT.write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        v = {a: b for a, b in v.items() if a not in ("profile", "dates")}
        print(k, json.dumps(v)[:900])


if __name__ == "__main__":
    main()
