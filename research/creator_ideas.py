"""Test trading ideas taken from Indian market YouTubers (see research/CREATOR_IDEAS.md).

Ideas (source channel in brackets):
  1. RSI regimes            [Malkansview]  "GFS": monthly, weekly and daily RSI all > 60 (bull) or all < 40 (bear);
                                           "range shift": daily RSI holds 40-80 (bull) or 20-60 (bear) for 40 days;
                                           "value buy": monthly RSI <= 45 while weekly RSI crosses up through 40.
  2. Volatility squeeze     [Ashish Kyal]  10-day historical volatility at a 2-year low -> a big move follows.
  3. Short-horizon analogs  [Kyal "1995/1997 repeating", Sharad "footprints"] the past windows shaped most like
                                           today predict the next month.
  4. Banks lead             [Malkansview]  BankNifty outperforming the Nifty -> Nifty does well next.

Every statistic is also computed on block-bootstrapped price paths (20-day blocks of real daily returns, so drift,
fat tails and short-term clustering are kept; for idea 4 Nifty and BankNifty are resampled with the same blocks).
The signal is rebuilt from scratch on each path. p = share of paths at least as extreme as the real data
(one-sided in the direction the creator claims). Overlapping forward windows are handled by this null.

Data: Yahoo daily closes, ^NSEI and ^NSEBANK, Sep 2007 onward. Results also split 2007-2016 vs 2017-2026.

    .venv/bin/python research/creator_ideas.py          -> research/out/creator_ideas.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.sources import yahoo_daily  # noqa: E402

RNG = np.random.default_rng(2026)
N_BOOT = 500
N_BOOT_ANALOG = 200
BLOCK = 20
SPLIT = pd.Timestamp("2017-01-01")


# ------------------------------------------------------------------ helpers

def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn)


def tf_rsi(close: pd.Series, rule: str) -> pd.Series:
    """RSI on weekly/monthly closes, mapped back to days with no look-ahead: a bar's RSI is known at its
    last trading day and carried forward; the bar still forming uses the close so far (as a live chart does)."""
    n = 14
    period = close.index.to_period(rule)
    last = close.groupby(period).tail(1)                    # one close per bar, at its last trading day
    d = last.diff()
    gains = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    losses = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    bar = pd.Series(np.arange(len(last)), index=last.index.to_period(rule))
    idx = bar.reindex(period).to_numpy()                    # each day -> its bar
    # previous completed bar's Wilder averages, then one Wilder step using today's close as this bar's close
    gp, lp, pc = gains.shift(1).to_numpy()[idx], losses.shift(1).to_numpy()[idx], last.shift(1).to_numpy()[idx]
    ch = close.to_numpy() - pc
    g = (gp * (n - 1) + np.clip(ch, 0, None)) / n
    lo = (lp * (n - 1) + np.clip(-ch, 0, None)) / n
    return pd.Series(100 - 100 / (1 + g / lo), index=close.index)


def fwd(logp: np.ndarray, h: int) -> np.ndarray:
    f = np.full(len(logp), np.nan)
    f[:-h] = logp[h:] - logp[:-h]
    return f


def boot_returns(r: np.ndarray, block=BLOCK) -> np.ndarray:
    L = len(r)
    starts = RNG.integers(0, L - block, size=int(np.ceil(L / block)))
    idx = (starts[:, None] + np.arange(block)).ravel()[:L]
    return idx


def to_close(r: np.ndarray, index, p0=1000.0) -> pd.Series:
    return pd.Series(p0 * np.exp(np.concatenate([[0.0], np.cumsum(r)])), index=index)


def pval(real, sims, side):
    sims = np.asarray([s for s in sims if np.isfinite(s)])
    if not np.isfinite(real) or not len(sims):
        return None
    return float((sims >= real).mean()) if side > 0 else float((sims <= real).mean())


def halves(index, mask_fn):
    """Apply mask_fn to the two sub-periods and return their statistics."""
    return {"2007-2016": mask_fn(index < SPLIT), "2017-2026": mask_fn(index >= SPLIT)}


# ------------------------------------------------------------------ 1. RSI regimes

def rsi_states(close: pd.Series) -> dict[str, np.ndarray]:
    d = rsi(close)
    w = tf_rsi(close, "W-FRI")
    m = tf_rsi(close, "M")
    dmin, dmax = d.rolling(40).min(), d.rolling(40).max()
    w_cross = ((w > 40) & (w.shift(1) <= 40)).rolling(10, min_periods=1).max().astype(bool)  # crossed up within 10 days
    return {
        "gfs_bull": ((d > 60) & (w > 60) & (m > 60)).to_numpy(),
        "gfs_bear": ((d < 40) & (w < 40) & (m < 40)).to_numpy(),
        "range_bull": ((dmin >= 40) & (dmax >= 60)).to_numpy(),
        "range_bear": ((dmax <= 60) & (dmin <= 40)).to_numpy(),
        "value_buy": ((m >= 35) & (m <= 50) & w_cross & (w > 40)).to_numpy(),
    }


CLAIM_SIDE = {"gfs_bull": 1, "gfs_bear": -1, "range_bull": 1, "range_bear": -1, "value_buy": 1}


def state_edges(close: pd.Series, h: int) -> dict[str, float]:
    lp = np.log(close.to_numpy())
    f = fwd(lp, h)
    ok = np.isfinite(f)
    base = f[ok].mean()
    out = {}
    for k, s in rsi_states(close).items():
        sel = s & ok
        out[k] = float(f[sel].mean() - base) if sel.sum() >= 20 else np.nan
    return out


def test_rsi(nifty: pd.Series) -> dict:
    r = np.diff(np.log(nifty.to_numpy()))
    res = {}
    for h in (21, 63):
        real = state_edges(nifty, h)
        sims = {k: [] for k in real}
        for _ in range(N_BOOT):
            c = to_close(r[boot_returns(r)], nifty.index)
            for k, v in state_edges(c, h).items():
                sims[k].append(v)
        states = rsi_states(nifty)
        lp = np.log(nifty.to_numpy())
        f = fwd(lp, h)
        ok = np.isfinite(f)
        for k, v in real.items():
            s = states[k]

            def edge(mask, s=s):
                sel = s & ok & mask
                return round(float(f[sel].mean() - f[ok & mask].mean()) * 100, 2) if sel.sum() >= 20 else None

            res[f"{k}_{h}d"] = {
                "share_of_days": round(float(s.mean()), 3),
                "edge_pct": round(v * 100, 2) if np.isfinite(v) else None,
                "boot_mean_edge_pct": round(float(np.nanmean(sims[k])) * 100, 2),
                "p": pval(v, sims[k], CLAIM_SIDE[k]),
                "halves_edge_pct": halves(nifty.index, edge),
            }
    # risk: forward 21-day realised volatility by GFS state (descriptive)
    d = np.diff(np.log(nifty.to_numpy()), prepend=np.nan)
    fv = pd.Series(d).rolling(21).std().shift(-21).to_numpy() * np.sqrt(252)
    st = rsi_states(nifty)
    res["fwd_vol_21d"] = {k: round(float(np.nanmean(fv[st[k]])) * 100, 1) for k in ("gfs_bull", "gfs_bear", "range_bull", "range_bear")}
    res["fwd_vol_21d"]["all"] = round(float(np.nanmean(fv)) * 100, 1)
    return res


# ------------------------------------------------------------------ 2. Volatility squeeze

def squeeze_stats(close: pd.Series, h=20) -> tuple[float, float, int]:
    lr = np.diff(np.log(close.to_numpy()), prepend=np.nan)
    s = pd.Series(lr, index=close.index)
    hv = s.rolling(10).std()
    low = hv <= hv.rolling(500, min_periods=250).quantile(0.05)
    fvol = s.rolling(h).std().shift(-h)                    # realised vol of the next h days
    fabs = (np.log(close).shift(-h) - np.log(close)).abs()  # size of the next h-day move
    ok = fvol.notna() & low.notna() & fabs.notna()
    sel = low & ok
    if sel.sum() < 20:
        return np.nan, np.nan, int(sel.sum())
    vol_ratio = float(fvol[sel].mean() / fvol[ok].mean())
    move_ratio = float(fabs[sel].mean() / fabs[ok].mean())
    return vol_ratio, move_ratio, int(sel.sum())


def test_squeeze(nifty: pd.Series) -> dict:
    r = np.diff(np.log(nifty.to_numpy()))
    vr, mr, n = squeeze_stats(nifty)
    sv, sm = [], []
    for _ in range(N_BOOT):
        a, b, _n = squeeze_stats(to_close(r[boot_returns(r)], nifty.index))
        sv.append(a)
        sm.append(b)
    # direction after a squeeze (descriptive)
    lr = pd.Series(np.diff(np.log(nifty.to_numpy()), prepend=np.nan), index=nifty.index)
    hv = lr.rolling(10).std()
    low = hv <= hv.rolling(500, min_periods=250).quantile(0.05)
    f20 = np.log(nifty).shift(-20) - np.log(nifty)
    # count separate episodes (squeeze days at least 20 days apart)
    days = np.flatnonzero(low.to_numpy())
    episodes = int((np.diff(days, prepend=-100) > 20).sum())
    return {
        "squeeze_days": n, "episodes": episodes,
        "next20_vol_vs_normal": round(vr, 2), "boot_mean": round(float(np.nanmean(sv)), 2), "p_vol": pval(vr, sv, 1),
        "next20_move_size_vs_normal": round(mr, 2), "boot_mean_move": round(float(np.nanmean(sm)), 2), "p_move": pval(mr, sm, 1),
        "next20_mean_return_pct": round(float(f20[low].mean()) * 100, 2),
        "all_days_mean_20d_pct": round(float(f20.mean()) * 100, 2),
        "share_up_after": round(float((f20[low] > 0).mean()), 2),
        "share_up_all": round(float((f20 > 0).mean()), 2),
    }


# ------------------------------------------------------------------ 3. Analogs

def analog_scores(lp: np.ndarray, L=40, H=21, K=10, start=750, step=5) -> tuple[float, float, float, np.ndarray, np.ndarray]:
    r = np.diff(lp)
    cs = np.concatenate([[0.0], np.cumsum(r)])
    n = len(cs)
    W = np.lib.stride_tricks.sliding_window_view(cs, L + 1)        # row j covers cs[j .. j+L]
    paths = W[:, 1:] - W[:, :1]                                     # cumulative path relative to window start
    mu = paths.mean(1, keepdims=True)
    sd = paths.std(1, keepdims=True)
    sd[sd == 0] = 1
    F = (paths - mu) / sd                                           # shape only
    end = np.arange(L, n)                                           # window j ends at cs index j+L
    fr = np.full(n, np.nan)
    fr[:-H] = cs[H:] - cs[:-H]
    preds, acts = [], []
    for t in range(start, n - H, step):
        j_t = t - L
        lim = j_t - H - L                                           # neighbour must end >= H days before t
        if lim < 200:
            continue
        dots = F[:lim] @ F[j_t]
        nb = np.argpartition(-dots, K)[:K]
        preds.append(np.nanmean(fr[end[nb]]))
        acts.append(fr[t])
    preds, acts = np.array(preds), np.array(acts)
    rho = spearmanr(preds, acts).statistic
    hit = float((np.sign(preds) == np.sign(acts)).mean())
    long_hit = float((acts > 0).mean())
    return float(rho), hit, long_hit, preds, acts


def test_analogs(nifty: pd.Series) -> dict:
    lp = np.log(nifty.to_numpy())
    r = np.diff(lp)
    out = {}
    for L, H in ((40, 21), (60, 63)):
        rho, hit, lh, preds, acts = analog_scores(lp, L=L, H=H)
        sims = []
        for _ in range(N_BOOT_ANALOG):
            rb = r[boot_returns(r)]
            s_rho, *_ = analog_scores(np.concatenate([[0.0], np.cumsum(rb)]), L=L, H=H)
            sims.append(s_rho)
        # trade it: long when analogs say up, flat otherwise
        long_when_up = float(acts[preds > 0].mean()) if (preds > 0).any() else np.nan
        out[f"L{L}_H{H}"] = {
            "rank_corr": round(rho, 3), "boot_mean": round(float(np.mean(sims)), 3), "p": pval(rho, sims, 1),
            "hit_rate": round(hit, 3), "always_long_hit": round(lh, 3),
            "mean_fwd_when_analogs_up_pct": round(long_when_up * 100, 2),
            "mean_fwd_all_pct": round(float(acts.mean()) * 100, 2),
            "n_forecasts": int(len(acts)),
        }
    return out


# ------------------------------------------------------------------ 4. Banks lead

def banks_corr(nifty: np.ndarray, bank: np.ndarray, look=63, H=21) -> float:
    ln, lb = np.log(nifty), np.log(bank)
    rel = (lb[look:] - lb[:-look]) - (ln[look:] - ln[:-look])       # rel[i] = window ending at i+look
    rel = np.concatenate([np.full(look, np.nan), rel])
    f = fwd(ln, H)
    idx = np.arange(look, len(ln) - H, H)                             # non-overlapping forecasts
    x, y = rel[idx], f[idx]
    ok = np.isfinite(x) & np.isfinite(y)
    return float(spearmanr(x[ok], y[ok]).statistic)


def test_banks(nifty: pd.Series, bank: pd.Series) -> dict:
    both = pd.concat([nifty, bank], axis=1, keys=["n", "b"]).dropna()
    n, b = both["n"].to_numpy(), both["b"].to_numpy()
    rn, rb = np.diff(np.log(n)), np.diff(np.log(b))
    out = {}
    for look in (21, 63):
        real = banks_corr(n, b, look=look)
        sims = []
        for _ in range(N_BOOT):
            idx = boot_returns(rn)
            sn = np.exp(np.concatenate([[0.0], np.cumsum(rn[idx])]))
            sb = np.exp(np.concatenate([[0.0], np.cumsum(rb[idx])]))
            sims.append(banks_corr(sn, sb, look=look))
        h = {}
        for name, mask in (("2007-2016", both.index < SPLIT), ("2017-2026", both.index >= SPLIT)):
            h[name] = round(banks_corr(n[mask], b[mask], look=look), 3)
        out[f"rel_{look}d_vs_next_21d"] = {"rank_corr": round(real, 3), "boot_mean": round(float(np.mean(sims)), 3),
                                           "p": pval(real, sims, 1), "halves": h}
    return out


# ------------------------------------------------------------------ main

def main():
    nifty = yahoo_daily("^NSEI", start="2007-01-01").dropna()
    bank = yahoo_daily("^NSEBANK", start="2007-01-01").dropna()
    nifty = nifty[~nifty.index.duplicated()]
    bank = bank[~bank.index.duplicated()]
    out = {"data": {"nifty": [str(nifty.index[0].date()), str(nifty.index[-1].date()), len(nifty)],
                    "banknifty": [str(bank.index[0].date()), str(bank.index[-1].date()), len(bank)]},
           "null": f"block bootstrap, {BLOCK}-day blocks; {N_BOOT} paths ({N_BOOT_ANALOG} for analogs)"}
    print("RSI regimes ...", flush=True)
    out["rsi"] = test_rsi(nifty)
    print("volatility squeeze ...", flush=True)
    out["squeeze"] = test_squeeze(nifty)
    print("analogs ...", flush=True)
    out["analogs"] = test_analogs(nifty)
    print("banks lead ...", flush=True)
    out["banks"] = test_banks(nifty, bank)
    dest = ROOT / "research" / "out" / "creator_ideas.json"
    dest.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
