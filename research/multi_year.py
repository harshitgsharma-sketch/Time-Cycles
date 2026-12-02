"""Nifty 50, 3–5 year view: can anything known today say something about the next 3 to 5 years?

Every idea is turned into a month-end signal that uses only data up to that month. Each signal is scored by its
rank correlation with the next 36-month and 60-month price return (the "3–5 year score" is the average of the two).

Directions (all adapted to a 3–5 year horizon):
  D1  Pattern twins        last 3 years' shape (stretched 0.75×–1.33×) matched to history; what followed the 5 closest
  D2  Volatility regimes   12-month volatility, and a two-state (calm/panic) hidden Markov model's panic probability
  D3  Tail echoes          number of ≤ −2.5% days and the skew of daily moves in the last year
  D4  Market words         last three 12-month returns coded Down / Modest / Up; what followed the same word before
  D5  Cycles               distance from the 5-year average; best-fitting 2–8 year sine wave projected forward
  D6  How it was made      position in the 3-year range; second half vs first half of the last year
  D7  Market time          trend efficiency over 2 years; total movement since the last 3-year high
  D8  Fractal echo         does the last 12 (6) months' shape reappear, stretched 5×, over the next 60 (30) months?
  D9  Night vs day         last year's overnight-gap return minus daytime return (Yahoo opens, 2007 on)
  D10 Anchors              distance below the all-time high, breakout above the old 3-year high, position between
                           round 1-2-5 levels (5,000 / 10,000 / 20,000 …)
  B   Visibility graph     how many past months the current month "sees" over the peaks in between (5-year window)
  Wider net (wild)         decade echo (the 5 years that ended 5 years ago), 10-year return, election cycle,
                           Jupiter–Saturn angle, lunar node (18.6 yr), sunspots (11 yr), and valuation for reference:
                           P/B, P/E, dividend yield, 5-year-earnings P/E (CAPE-5), 3-year earnings growth

Nulls:
  price-based signals  500 synthetic price paths built from 1-year blocks of real daily moves (keeps volatility
                       clustering within a year, removes any multi-year link). Signal and future return are recomputed
                       on every path exactly as on the real one, so overlapping windows and small-sample bias
                       (Stambaugh) are in the null; p is measured around the null's own centre.
  other signals        phase-randomised surrogates of the signal (IAAFT, 2,000): same values, same slow rhythm.
  every signal         circular shift of the signal against the future returns (every shift of 3+ years) as a check;
                       it is too coarse (~250 shifts) to survive correction on its own, but must also be below 0.05.
  Holm within two families: the wild directions (24 signals) and valuation (5, reference only).
  Era check: same sign, and |rho| >= 0.1, in both halves of the start dates.

Trade rule (walk-forward, no hindsight): each month the signal's percentile is taken against its own history so far and
its direction is learned only from outcomes already known; "green" = most favourable 30%, "red" = least favourable 30%.

    .venv/bin/python research/fetch_nifty_ohlc.py   # once
    .venv/bin/python research/multi_year.py         -> research/out/multi_year.json  (~5 min)
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "out"
RNG = np.random.default_rng(53)
NP = int(__import__("os").environ.get("NP", 500))
BLOCK = 252
HS = (36, 60)
ELECTIONS = ["1991-06-20", "1996-05-10", "1998-03-02", "1999-10-06", "2004-05-13", "2009-05-16", "2014-05-16",
             "2019-05-23", "2024-06-04"]


# ------------------------------------------------------------------ data

def load():
    c = pd.read_csv(ROOT / "data" / "nse" / "nifty50_close_daily.csv", index_col=0, parse_dates=True)["close"]
    c = c[c > 0]
    v = pd.read_csv(ROOT / "data" / "nse" / "nifty50_monthly_valuation.csv", index_col=0, parse_dates=True)
    o = pd.read_csv(ROOT / "data" / "nse" / "nifty50_ohlc_yahoo.csv", index_col=0, parse_dates=True)
    eph = pd.read_csv(ROOT / "data" / "ephemeris_daily.csv", index_col=0, parse_dates=True)
    ss = pd.read_csv(ROOT / "data" / "external" / "sunspots_monthly.csv", sep=";", header=None)
    ss = pd.Series(ss[3].astype(float).values,
                   index=pd.to_datetime(dict(year=ss[0], month=ss[1], day=1)) + pd.offsets.MonthEnd(0))
    ss = ss[ss >= 0]
    return c, v, o, eph, ss


def month_end(daily):
    """Month-end values labelled by calendar month end; the current (unfinished) month is dropped."""
    m = daily.resample("ME").last().dropna()
    if (m.index[-1] - daily.index[-1]).days > 7:
        m = m.iloc[:-1]
    return m


def forward(lm, h):
    return lm.shift(-h) - lm


# ------------------------------------------------------------------ price-only signals (recomputed on every path)

def _hmm_panic(x, iters=25):
    """Two-state Gaussian HMM on monthly returns; filtered probability of the high-volatility state."""
    x = np.asarray(x, float)
    n = len(x)
    mu = np.array([x.mean(), x.mean()])
    sd = np.array([x.std() * 0.7, x.std() * 1.5])
    A = np.array([[0.95, 0.05], [0.10, 0.90]])
    pi = np.array([0.5, 0.5])
    for _ in range(iters):
        B = np.exp(-0.5 * ((x[:, None] - mu) / sd) ** 2) / sd + 1e-300
        al = np.empty((n, 2)); cs = np.empty(n)
        a = pi * B[0]; cs[0] = a.sum(); al[0] = a / cs[0]
        for t in range(1, n):
            a = (al[t - 1] @ A) * B[t]; cs[t] = a.sum(); al[t] = a / cs[t]
        be = np.empty((n, 2)); be[-1] = 1
        for t in range(n - 2, -1, -1):
            b = A @ (B[t + 1] * be[t + 1]); be[t] = b / cs[t + 1]
        g = al * be; g /= g.sum(1, keepdims=True)
        xi = (al[:-1, :, None] * A[None] * (B[1:] * be[1:])[:, None, :]) / cs[1:, None, None]
        A = xi.sum(0) / xi.sum((0, 2))[:, None]
        pi = g[0]
        w = g.sum(0)
        mu = (g * x[:, None]).sum(0) / w
        sd = np.sqrt((g * (x[:, None] - mu) ** 2).sum(0) / w) + 1e-6
    B = np.exp(-0.5 * ((x[:, None] - mu) / sd) ** 2) / sd + 1e-300
    al = np.empty((n, 2)); a = pi * B[0]; al[0] = a / a.sum()
    for t in range(1, n):
        a = (al[t - 1] @ A) * B[t]; al[t] = a / a.sum()
    return al[:, int(np.argmax(sd))]


def _zrows(W):
    W = W - W.mean(1, keepdims=True)
    return W / (W.std(1, keepdims=True) + 1e-12)


def _twins(y, f60, L=36, scales=(27, 36, 48), npt=37, k=5, gap=12, start=114):
    """For each month t: mean 5-year outcome of the k past windows whose shape best matches the last L months."""
    n = len(y)
    banks = {}
    for w in scales:
        ends = np.arange(w - 1, n)
        xs = np.linspace(0, w - 1, npt)
        W = np.array([np.interp(xs, np.arange(w), y[e - w + 1:e + 1]) for e in ends])
        banks[w] = (ends, _zrows(W))
    q_ends, q_bank = banks[L]
    out = np.full(n, np.nan)
    for t in range(start, n):
        Q = q_bank[t - (L - 1)]
        d_all, e_all = [], []
        for w in scales:
            ends, B = banks[w]
            sel = ends <= t - 60
            if not sel.any():
                continue
            d_all.append(np.sqrt(((B[sel] - Q) ** 2).sum(1)))
            e_all.append(ends[sel])
        if not d_all:
            continue
        d = np.concatenate(d_all); e = np.concatenate(e_all)
        order = np.argsort(d)
        picked = []
        for i in order:
            if all(abs(e[i] - p) >= gap for p in picked):
                picked.append(e[i])
                if len(picked) == k:
                    break
        if len(picked) == k:
            out[t] = np.mean(f60[picked])
    return out


def _words(lm, f60, min_cases=6):
    """Code the last three 12-month returns as D (<0) / M (0–15%) / U (>15%); signal = average 5-year outcome after
    the same three-year word in the past (only outcomes already known)."""
    y = lm.values
    n = len(y)
    r12 = np.full(n, np.nan); r12[12:] = y[12:] - y[:-12]
    code = np.where(r12 < 0, 0, np.where(r12 < np.log(1.15), 1, 2)).astype(float)
    code[np.isnan(r12)] = np.nan
    word = np.full(n, np.nan)
    ok = np.arange(n) >= 36
    word[ok] = code[ok] * 9 + code[np.where(ok)[0] - 12] * 3 + code[np.where(ok)[0] - 24]
    out = np.full(n, np.nan)
    for t in range(96, n):
        if np.isnan(word[t]):
            continue
        u = np.arange(36, t - 60 + 1)
        u = u[(word[u] == word[t]) & ~np.isnan(f60[u])]
        # count distinct episodes (cases at least 12 months apart)
        if len(u) and (np.diff(u) >= 12).sum() + 1 >= min_cases // 2 and len(u) >= min_cases:
            out[t] = f60[u].mean()
    return out, word


def _cycle_proj(y, win=180, periods=np.arange(24, 97, 3), h=48):
    """Fit the best single sine wave (2–8 years) to the last 15 years of detrended log price; project its change
    over the next h months."""
    n = len(y)
    tau = np.arange(win, dtype=float)
    X = np.stack([np.stack([np.sin(2 * np.pi * tau / P), np.cos(2 * np.pi * tau / P)], 1) for P in periods])
    pinv = np.linalg.pinv(X)  # (nP, 2, win)
    tproj = np.array([win - 1, win - 1 + h], float)
    Xp = np.stack([np.stack([np.sin(2 * np.pi * tproj / P), np.cos(2 * np.pi * tproj / P)], 1) for P in periods])
    D = np.stack([np.ones(win), tau], 1)
    Dp = np.linalg.pinv(D)
    out = np.full(n, np.nan)
    best_p = np.full(n, np.nan)
    for t in range(win - 1, n):
        z = y[t - win + 1:t + 1]
        z = z - D @ (Dp @ z)
        c = pinv @ z  # (nP, 2)
        fit = np.einsum("pwk,pk->pw", X, c)
        ss = (fit ** 2).sum(1)
        b = int(np.argmax(ss))
        proj = Xp[b] @ c[b]
        out[t] = proj[1] - proj[0]
        best_p[t] = periods[b]
    return out, best_p


def _visibility_degree(y, win=60):
    """Natural visibility graph: how many of the previous win-1 months the current month can 'see'."""
    n = len(y)
    out = np.full(n, np.nan)
    for t in range(win - 1, n):
        w = y[t - win + 1:t + 1]
        L = win - 1
        a = (w[:L] - w[L]) / (L - np.arange(L))
        rev = a[::-1]
        run = np.maximum.accumulate(rev)
        out[t] = 1 + (rev[1:] > run[:-1]).sum()
    return out


def _movement_since_high(lc, win=756):
    r = np.abs(np.diff(lc, prepend=lc[0]))
    cs = np.cumsum(r)
    n = len(lc)
    out = np.full(n, np.nan)
    from collections import deque
    dq = deque()  # indices with decreasing lc (sliding max)
    for i in range(n):
        while dq and lc[dq[-1]] <= lc[i]:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - win:
            dq.popleft()
        if i >= win - 1:
            out[i] = cs[i] - cs[dq[0]]
    return out


def price_signals(close, with_heavy=True):
    """All price-only signals at month ends, plus forward 36/60-month log returns. close: daily close Series."""
    lc = np.log(close)
    r = lc.diff()
    lm = month_end(lc)
    me_idx = lm.index
    y = lm.values
    f = {h: forward(lm, h).values for h in HS}

    def at_me(s):
        return month_end(pd.Series(s, index=close.index)).reindex(me_idx).values

    S = {}
    ma60 = lm.rolling(60).mean()
    S["trend_dev"] = (lm - ma60).values
    S["drawdown"] = at_me((lc - lc.cummax()).values)
    hi36 = lc.rolling(756).max(); lo36 = lc.rolling(756).min()
    S["range_pos"] = at_me(((lc - lo36) / (hi36 - lo36)).values)
    old_hi = lm.shift(12).rolling(25).max()
    S["breakout"] = (lm - old_hi).values
    S["vol12"] = at_me(r.rolling(252).std().values * np.sqrt(252))
    S["tail_days"] = at_me((r <= np.log(0.975)).astype(float).rolling(252).sum().values)
    S["skew12"] = at_me(r.rolling(252).skew().values)
    S["efficiency"] = at_me(((lc - lc.shift(504)) / r.abs().rolling(504).sum()).values)
    S["move_since_high"] = at_me(_movement_since_high(lc.values))
    S["halves"] = ((lm - lm.shift(6)) - (lm.shift(6) - lm.shift(12))).values
    S["mom12"] = (lm - lm.shift(12)).values
    S["decade_echo"] = (lm.shift(60) - lm.shift(120)).values
    S["ten_year"] = (lm - lm.shift(120)).values
    lo = np.floor(np.log10(np.exp(y)))
    ladder = np.array([1, 2, 5, 10])
    pos = np.full(len(y), np.nan)
    for i, (v, e) in enumerate(zip(np.exp(y), lo)):
        base = 10 ** e
        j = np.searchsorted(ladder * base, v, side="right") - 1
        a, b = ladder[j] * base, ladder[j + 1] * base
        pos[i] = (np.log(v) - np.log(a)) / (np.log(b) - np.log(a))
    S["round_ladder"] = pos
    S["visibility"] = _visibility_degree(y)
    if with_heavy:
        S["hmm_panic"] = np.r_[np.nan, _hmm_panic(np.diff(y))]
        S["twins"] = _twins(y, f[60])
        S["words"], _ = _words(lm, f[60])
        S["cycle_proj"], _ = _cycle_proj(y)
    return lm, f, S


def fractal_echo(lm):
    """Mean correlation between the z-scored shape of the last L months and the next 5L months (sampled to L+1 points)."""
    y = lm.values
    out = {}
    for L in (12, 6):
        cs = []
        for t in range(L, len(y) - 5 * L):
            past = y[t - L:t + 1]
            fut = y[t:t + 5 * L + 1:5]
            if past.std() > 0 and fut.std() > 0:
                cs.append(np.corrcoef(past, fut)[0, 1])
        out[L] = float(np.mean(cs))
    return out


# ------------------------------------------------------------------ statistics

def rank(a):
    return pd.Series(a).rank().values


def spearman(s, f):
    ok = ~np.isnan(s) & ~np.isnan(f)
    if ok.sum() < 24:
        return np.nan
    a, b = rank(s[ok]), rank(f[ok])
    return float(np.corrcoef(a, b)[0, 1])


def score(s, f):
    return np.nanmean([spearman(s, f[h]) for h in HS])


def shift_p(s, f, min_shift=36):
    """Circular shift of the signal over its own available months, against fixed future returns; every shift used."""
    ok = np.where(~np.isnan(s))[0]
    if len(ok) < 2 * min_shift + 12:
        return np.nan, 0
    lo, hi = ok[0], ok[-1] + 1
    seg = s[lo:hi].copy()
    obs = score(s, f)
    null = []
    for k in range(min_shift, len(seg) - min_shift + 1):
        ss = np.full_like(s, np.nan)
        ss[lo:hi] = np.roll(seg, k)
        null.append(score(ss, f))
    null = np.array(null)
    null = null[~np.isnan(null)]
    return float(((np.abs(null) >= abs(obs) - 1e-12).sum() + 1) / (len(null) + 1)), len(null)


def iaaft(x, rng, n_iter=30):
    """Surrogate with the same values and (nearly) the same autocorrelation as x, phases randomised."""
    amp = np.abs(np.fft.rfft(x))
    srt = np.sort(x)
    y = rng.permutation(x)
    for _ in range(n_iter):
        ph = np.angle(np.fft.rfft(y))
        y = np.fft.irfft(amp * np.exp(1j * ph), n=len(x))
        y = srt[np.argsort(np.argsort(y))]
    return y


def surrogate_p(s, f, n=2000, rng=None):
    rng = rng or np.random.default_rng(7)
    ok = np.where(~np.isnan(s))[0]
    lo, hi = ok[0], ok[-1] + 1
    seg = pd.Series(s[lo:hi]).ffill().values
    mask = np.isnan(s[lo:hi])
    obs = score(s, f)
    null = []
    for _ in range(n):
        ss = np.full_like(s, np.nan)
        y = iaaft(seg, rng)
        y[mask] = np.nan
        ss[lo:hi] = y
        null.append(score(ss, f))
    null = np.array(null)
    return float(((np.abs(null) >= abs(obs) - 1e-12).sum() + 1) / (n + 1))


def boot_paths(close, n):
    r = np.diff(np.log(close.values))
    N = len(r)
    for _ in range(n):
        starts = RNG.integers(0, N, size=N // BLOCK + 2)
        idx = (starts[:, None] + np.arange(BLOCK)[None]).ravel()[:N] % N
        lp = np.log(close.values[0]) + np.r_[0, np.cumsum(r[idx])]
        yield pd.Series(np.exp(lp), index=close.index)


def halves_rho(s, f):
    ok = np.where(~np.isnan(s) & ~np.isnan(f[60]))[0]
    if len(ok) < 48:
        return np.nan, np.nan, ""
    mid = ok[len(ok) // 2]
    a = s.copy(); a[mid:] = np.nan
    b = s.copy(); b[:mid] = np.nan
    return score(a, f), score(b, f), mid


def holm(ps):
    ps = np.asarray(ps, float)
    order = np.argsort(ps)
    adj = np.empty_like(ps)
    run = 0
    m = len(ps)
    for i, j in enumerate(order):
        run = max(run, min(1, (m - i) * ps[j]))
        adj[j] = run
    return adj


def ann(x, h):
    return (np.exp(np.asarray(x) * 12 / h) - 1) * 100


def walk_forward(s, f, idx, start="2000-01-31", min_known=36):
    """Each month: percentile of s against its own past; direction = sign of the rank correlation among pairs whose
    60-month outcome is already known (36-month as fallback). Returns state per month: +1 green, −1 red, 0 neutral."""
    n = len(s)
    state = np.full(n, np.nan)
    pct = np.full(n, np.nan)
    dirn = np.full(n, np.nan)
    t0 = int(np.searchsorted(idx, pd.Timestamp(start)))
    for t in range(t0, n):
        if np.isnan(s[t]):
            continue
        hist = s[:t + 1][~np.isnan(s[:t + 1])]
        if len(hist) < 60:
            continue
        p = (hist < s[t]).mean() + 0.5 * (hist == s[t]).mean()
        d = np.nan
        for h in (60, 36):
            u = np.arange(0, t - h + 1)
            u = u[~np.isnan(s[u]) & ~np.isnan(f[h][u])]
            if len(u) >= min_known:
                d = np.sign(spearman(s[u], f[h][u]))
                break
        if np.isnan(d) or d == 0:
            continue
        good = p if d > 0 else 1 - p
        pct[t] = good
        dirn[t] = d
        state[t] = 1 if good >= 0.7 else (-1 if good <= 0.3 else 0)
    return state, pct, dirn


def rule_stats(state, f, idx):
    out = {}
    for h in HS:
        fh = f[h]
        ok = ~np.isnan(state) & ~np.isnan(fh)
        row = {}
        for lab, val in (("green", 1), ("neutral", 0), ("red", -1), ("all", None)):
            sel = ok & ((state == val) if val is not None else True)
            v = fh[sel]
            if len(v) < 6:
                row[lab] = None
                continue
            row[lab] = {"n": int(len(v)), "median_ann": round(float(np.median(ann(v, h))), 1),
                        "up": round(float((v > 0).mean()), 2), "worst_ann": round(float(ann(v.min(), h)), 1),
                        "episodes": int(np.sum(np.diff(np.r_[0, np.where(sel)[0]]) > 1)) if val is not None else None}
        out[str(h)] = row
    return out


def quintiles(s, f):
    rows = []
    ok = ~np.isnan(s) & ~np.isnan(f[60])
    if ok.sum() < 30:
        return rows
    edges = np.nanpercentile(s[~np.isnan(s)], [20, 40, 60, 80])
    q = np.digitize(s, edges)
    for k in range(5):
        row = {"q": k + 1}
        for h in HS:
            v = f[h][(q == k) & ~np.isnan(s) & ~np.isnan(f[h])]
            row[f"ann{h}"] = round(float(np.median(ann(v, h))), 1) if len(v) >= 5 else None
            row[f"up{h}"] = round(float((v > 0).mean()), 2) if len(v) >= 5 else None
            row[f"n{h}"] = int(len(v))
        rows.append(row)
    return rows


# ------------------------------------------------------------------ catalogue

CAT = {
    # id: (direction family, name, what it measures, price-based?)
    "twins": ("D1 Pattern twins", "Pattern twins", "Average 5-year outcome after the 5 past windows whose shape best matches the last 3 years (stretched 0.75×–1.33×).", True),
    "vol12": ("D2 Volatility regimes", "12-month volatility", "Annualised volatility of daily moves over the last year.", True),
    "hmm_panic": ("D2 Volatility regimes", "Panic-state probability", "Probability (two-state hidden Markov model on monthly moves) that the market is in its high-volatility state.", True),
    "tail_days": ("D3 Tail echoes", "Crash days in the last year", "Number of days down 2.5% or more in the last 12 months.", True),
    "skew12": ("D3 Tail echoes", "Skew of daily moves", "Whether the last year's big days were mostly up (positive) or down (negative).", True),
    "words": ("D4 Market words", "Three-year word", "Last three 12-month returns coded Down / Modest / Up; average 5-year outcome after the same word in the past.", True),
    "trend_dev": ("D5 Cycles", "Distance from 5-year average", "How far the index is above its own 5-year average (log %).", True),
    "cycle_proj": ("D5 Cycles", "Projected sine cycle", "Best-fitting 2–8 year wave in the last 15 years of detrended price, projected 4 years ahead.", True),
    "range_pos": ("D6 How it was made", "Position in 3-year range", "0 = at the 3-year low, 1 = at the 3-year high.", True),
    "halves": ("D6 How it was made", "Late vs early year", "Last 6 months' return minus the 6 months before.", True),
    "efficiency": ("D7 Market time", "Trend efficiency (2 years)", "Net 2-year move divided by all the movement it took (−1 to 1).", True),
    "move_since_high": ("D7 Market time", "Movement since the 3-year high", "Total daily movement since the 3-year high: how much 'market time' has passed.", True),
    "mom12": ("D8 Fractal echo", "Last 12 months, scaled up", "If shapes echo at 5× scale, last year's direction would carry over the next 5 years.", True),
    "night_day": ("D9 Night vs day", "Overnight minus daytime", "Last year's overnight-gap return minus its daytime return (2007 on).", False),
    "drawdown": ("D10 Anchors", "Below the all-time high", "Distance below the all-time high (log %).", True),
    "breakout": ("D10 Anchors", "Breakout above old high", "Price vs the highest month-end of 1–3 years ago.", True),
    "round_ladder": ("D10 Anchors", "Round-number ladder", "Position between round 1-2-5 levels (e.g. 10,000 → 20,000 → 50,000).", True),
    "visibility": ("B Visibility graph", "Visibility degree", "How many of the previous 59 months the current month 'sees' over the peaks in between.", True),
    "decade_echo": ("Wider net", "Decade echo", "Return of the 5 years that ended 5 years ago.", True),
    "ten_year": ("Wider net", "Last 10 years' return", "Long-run mean reversion: the 10-year return.", True),
    "election": ("Wider net", "Election cycle", "Months since the last general-election result.", False),
    "jup_sat": ("Wider net", "Jupiter–Saturn angle", "Cosine of the angle between Jupiter and Saturn (1 = together, −1 = opposite; ~20-year cycle).", False),
    "node": ("Wider net", "Lunar node (18.6 yr)", "Cosine of the Moon's node longitude (Rahu), an 18.6-year cycle.", False),
    "sunspots": ("Wider net", "Sunspots (11 yr)", "12-month average sunspot number.", False),
    "pb": ("Valuation (reference)", "P/B", "Price to book.", False),
    "pe": ("Valuation (reference)", "P/E", "Price to trailing earnings.", False),
    "dy": ("Valuation (reference)", "Dividend yield", "Dividend yield (%).", False),
    "cape5": ("Valuation (reference)", "CAPE-5", "Price over the average of the last 5 years' earnings.", False),
    "eps_growth": ("Valuation (reference)", "3-year earnings growth", "Growth in index earnings over the last 3 years.", False),
}


def other_signals(lm, v, o, eph, ss):
    idx = lm.index
    S = {}
    # D9 night vs day
    oc = o.copy()
    oc["on"] = np.log(oc.open / oc.close.shift())
    oc["day"] = np.log(oc.close / oc.open)
    nd = (oc["on"].rolling(252).sum() - oc["day"].rolling(252).sum())
    S["night_day"] = month_end(nd.dropna()).reindex(idx).values
    # election
    el = pd.to_datetime(ELECTIONS)
    ms = []
    for d in idx:
        past = el[el <= d]
        ms.append((d - past[-1]).days / 30.44 if len(past) else np.nan)
    S["election"] = np.array(ms)
    e = eph.resample("ME").last().reindex(idx)
    S["jup_sat"] = np.cos(np.radians(e.jupiter - e.saturn)).values
    S["node"] = np.cos(np.radians(e.rahu)).values
    S["sunspots"] = ss.rolling(12).mean().reindex(idx).values
    vm = v.copy()
    vm.index = vm.index + pd.offsets.MonthEnd(0)
    vm = vm[~vm.index.duplicated(keep="last")].reindex(idx)
    S["pb"] = vm.pb.values
    S["pe"] = vm.pe.where(vm.pe < 80).values
    S["dy"] = vm.dy.values
    eps = np.exp(lm) / vm.pe.where(vm.pe < 80)
    S["cape5"] = (np.exp(lm) / eps.rolling(60, min_periods=54).mean()).values
    S["eps_growth"] = np.log(eps / eps.shift(36)).values
    return S


def night_day_boot(o, n):
    """Synthetic paths for the overnight/daytime signal: resample (overnight, daytime) pairs in 1-year blocks."""
    on = np.log(o.open / o.close.shift()).values[1:]
    dy = np.log(o.close / o.open).values[1:]
    N = len(on)
    for _ in range(n):
        st = RNG.integers(0, N, size=N // BLOCK + 2)
        k = (st[:, None] + np.arange(BLOCK)[None]).ravel()[:N] % N
        a, b = on[k], dy[k]
        lc = np.log(o.close.values[0]) + np.r_[0, np.cumsum(a + b)]
        idx = o.index
        lcs = pd.Series(lc, index=idx)
        lm = month_end(lcs)
        sig = pd.Series(np.r_[np.nan, a - b], index=idx).rolling(252).sum()
        s = month_end(sig.dropna()).reindex(lm.index).values
        yield s, {h: forward(lm, h).values for h in HS}


# ------------------------------------------------------------------ main

def main():
    t_start = time.time()
    close, v, o, eph, ss = load()
    lm, f, S = price_signals(close)
    S.update(other_signals(lm, v, o, eph, ss))
    idx = lm.index
    echo = fractal_echo(lm)
    print(f"data {idx[0]:%Y-%m} .. {idx[-1]:%Y-%m}, {len(idx)} months; signals {len(S)}")

    # bootstrap null for price-based signals
    price_ids = [k for k, c in CAT.items() if c[3]]
    null = {k: [] for k in price_ids}
    echo_null = {12: [], 6: []}
    for i, path in enumerate(boot_paths(close, NP)):
        lmb, fb, Sb = price_signals(path)
        for k in price_ids:
            null[k].append(score(Sb[k], fb))
        e = fractal_echo(lmb)
        for L in echo_null:
            echo_null[L].append(e[L])
        if (i + 1) % 50 == 0:
            print(f"  paths {i + 1}/{NP}  {time.time() - t_start:.0f}s", flush=True)
    nd_null = [score(s, fb) for s, fb in night_day_boot(o, NP)]
    # night/day uses Yahoo closes for its own forward returns
    lm_y = month_end(np.log(o.close))
    f_y = {h: forward(lm_y, h).reindex(idx).values for h in HS}

    rows = []
    for k, (fam, name, desc, is_price) in CAT.items():
        s = S[k]
        ff = f_y if k == "night_day" else f
        obs = score(s, ff)
        r36, r60 = spearman(s, ff[36]), spearman(s, ff[60])
        p_sh, n_sh = shift_p(s, ff)
        if is_price or k == "night_day":
            nl = np.array(nd_null if k == "night_day" else null[k], float)
            nl = nl[~np.isnan(nl)]
            c = nl.mean()
            p_b = float(((np.abs(nl - c) >= abs(obs - c) - 1e-12).sum() + 1) / (len(nl) + 1))
            bias = float(c)
        else:
            p_b, bias = np.nan, np.nan
        p_sur = surrogate_p(s, ff) if not (is_price or k == "night_day") else np.nan
        p = p_b if not np.isnan(p_b) else p_sur
        h1, h2, mid = halves_rho(s, ff)
        okm = ~np.isnan(s) & ~np.isnan(ff[60])
        first = idx[np.where(~np.isnan(s))[0][0]]
        state, pct, dirn = walk_forward(s, ff, idx)
        last = np.where(~np.isnan(s))[0][-1]
        hist = s[~np.isnan(s)]
        now_pct = float((hist < s[last]).mean() + 0.5 * (hist == s[last]).mean())
        rows.append({
            "id": k, "family": fam, "name": name, "desc": desc, "price_based": is_price or k == "night_day",
            "from": f"{first:%b %Y}", "n_starts_5y": int(okm.sum()), "independent_5y": round(okm.sum() / 60, 1),
            "rho36": round(r36, 3), "rho60": round(r60, 3), "score": round(obs, 3),
            "p_boot": None if np.isnan(p_b) else round(p_b, 4),
            "p_surr": None if np.isnan(p_sur) else round(p_sur, 4), "p_shift": round(p_sh, 4), "n_shift": n_sh,
            "null_centre": None if np.isnan(bias) else round(bias, 3), "p": round(p, 4),
            "era1": None if np.isnan(h1) else round(h1, 3), "era2": None if np.isnan(h2) else round(h2, 3),
            "era_split": f"{idx[mid]:%b %Y}" if mid != "" else "",
            "quintiles": quintiles(s, ff), "rule": rule_stats(state, ff, idx),
            "now": {"date": f"{idx[last]:%b %Y}", "value": round(float(s[last]), 4), "pct": round(now_pct, 2),
                    "state": None if np.isnan(state[last]) else int(state[last]),
                    "good_pct": None if np.isnan(pct[last]) else round(float(pct[last]), 2),
                    "learned_dir": None if np.isnan(dirn[last]) else int(dirn[last])},
            "_series": s, "_state": state, "_ff": ff,
        })
    adj = np.empty(len(rows))
    for fam_is_val in (True, False):
        sel = [i for i, r in enumerate(rows) if (r["family"].startswith("Valuation")) == fam_is_val]
        adj[sel] = holm([rows[i]["p"] for i in sel])
    for r, a in zip(rows, adj):
        r["p_adj"] = round(float(a), 4)
        r["holm_family"] = "valuation" if r["family"].startswith("Valuation") else "wild"
        same = (r["era1"] is not None and r["era2"] is not None and np.sign(r["era1"]) == np.sign(r["score"]) == np.sign(r["era2"])
                and min(abs(r["era1"]), abs(r["era2"])) >= 0.1)
        r["era_ok"] = bool(same)
        a = a if r["p_shift"] < 0.05 else max(a, 0.05)  # the plain shift check must agree
        r["verdict"] = ("holds" if a < 0.05 and same else "era" if a < 0.05 else
                        "near" if r["p"] < 0.05 else "hint" if r["p"] < 0.10 else "no")

    # composite of what passed (selection uses the full history — flagged on the page)
    keep = [r for r in rows if r["verdict"] in ("holds", "era")]
    comp = None
    if keep:
        G = []
        for r in keep:
            st, pc, _ = walk_forward(r["_series"], r["_ff"], idx)
            G.append(pc)
        g = np.nanmean(np.array(G), 0)
        cst = np.where(np.isnan(g), np.nan, np.where(g >= 0.7, 1, np.where(g <= 0.3, -1, 0)))
        comp = {"members": [r["id"] for r in keep], "rule": rule_stats(cst, f, idx),
                "series": [[f"{d:%Y-%m}", None if np.isnan(x) else round(float(x), 3)] for d, x in zip(idx, g)],
                "now": None if np.isnan(g[-1]) else round(float(g[-1]), 2)}

    # series for charts: index level, forward returns, each signal and its walk-forward state
    charts = {"dates": [f"{d:%Y-%m}" for d in idx], "level": [round(float(np.exp(x)), 1) for x in lm.values],
              "f36": [None if np.isnan(x) else round(float(ann(x, 36)), 1) for x in f[36]],
              "f60": [None if np.isnan(x) else round(float(ann(x, 60)), 1) for x in f[60]]}
    for r in rows:
        r["series"] = [None if np.isnan(x) else round(float(x), 4) for x in r.pop("_series")]
        r["state"] = [None if np.isnan(x) else int(x) for x in r.pop("_state")]
        ff = r.pop("_ff")
        if r["id"] == "night_day":
            r["f60_own"] = [None if np.isnan(x) else round(float(ann(x, 60)), 1) for x in ff[60]]

    echo_out = {}
    for L in (12, 6):
        nl = np.array(echo_null[L]); c = nl.mean()
        echo_out[str(L)] = {"obs": round(echo[L], 3), "null_centre": round(float(c), 3),
                            "p": round(float(((np.abs(nl - c) >= abs(echo[L] - c)).sum() + 1) / (len(nl) + 1)), 4)}

    unc = {}
    for h in HS:
        v_ = f[h][~np.isnan(f[h])]
        unc[str(h)] = {"median_ann": round(float(np.median(ann(v_, h))), 1), "up": round(float((v_ > 0).mean()), 2)}
    res = {"asof": f"{close.index[-1]:%d %b %Y}", "months": len(idx), "paths": NP, "block_days": BLOCK,
           "signals": rows, "fractal_echo": echo_out, "composite": comp, "unconditional": unc, "charts": charts,
           "runtime_s": round(time.time() - t_start)}
    OUT.mkdir(exist_ok=True)
    (OUT / "multi_year.json").write_text(json.dumps(res, default=lambda x: None if isinstance(x, float) and np.isnan(x) else x))
    print(f"\n{'signal':32s} {'r36':>6s} {'r60':>6s} {'pB':>6s} {'pSur':>6s} {'pS':>6s} {'adj':>6s} {'era1':>6s} {'era2':>6s} verdict  now")
    for r in sorted(rows, key=lambda r: r["p"]):
        print(f"{r['name'][:32]:32s} {r['rho36']:6.2f} {r['rho60']:6.2f} {str(r['p_boot'])[:6]:>6s} {str(r['p_surr'])[:6]:>6s} {r['p_shift']:6.3f} "
              f"{r['p_adj']:6.3f} {str(r['era1'])[:6]:>6s} {str(r['era2'])[:6]:>6s} {r['verdict']:7s} {r['now']}")
    print("fractal echo", echo_out)
    if comp:
        print("composite", comp["members"], comp["rule"], comp["now"])
    print(f"done in {time.time() - t_start:.0f}s")


if __name__ == "__main__":
    main()
