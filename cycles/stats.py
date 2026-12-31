"""Shared statistics for the whole repo (areas/ and research/).

Spectral tests against noise, turning points and simple permutation tests (used by the ten areas), plus the
regression, null, multiple-testing, volatility and performance tools of the pre-registered studies (moved here from
research/lab.py, which re-exports them). Asset-Classes' model court reads spectral_test, holm and the permutation
tests: keep their behaviour unchanged unless a test explains why.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import optimize
from scipy import stats as sps
from scipy.signal import find_peaks, lfilter, periodogram

PAD = 8


def _detrend(y):
    t = np.arange(len(y))
    return y - np.polyval(np.polyfit(t, y, 1), t)


def _pgram(y, nfft):
    return periodogram(_detrend(y), window="hann", detrend=False, nfft=nfft)


def spectral_test(y, kind="rw", n_sur=1000, min_period=4, max_frac=1 / 3, seed=1, k=4):
    """Spectrum of y versus surrogate noise.

    kind="rw":  y is a level that wanders (prices). Surrogates = random walks
                built by resampling y's own changes.
    kind="ar1": y is a stationary series (growth, sunspots, an index). Surrogates =
                AR(1) "red noise" with the same variance and lag-1 autocorrelation.

    Returns periods (in samples), power, the 95% per-period noise band, the
    family-wise multiplier (how far above the band the *highest* random peak
    goes 95% of the time) and the top peaks.
    """
    y = np.asarray(y, dtype=float)
    y = y[np.isfinite(y)]
    n = len(y)
    nfft = PAD * n
    f, p = _pgram(y, nfft)
    with np.errstate(divide="ignore"):
        per = np.where(f > 0, 1 / f, np.inf)
    keep = (f > 0) & (per >= min_period) & (per <= n * max_frac)
    rng = np.random.default_rng(seed)

    sur = np.empty((n_sur, keep.sum()))
    if kind == "rw":
        # Random walk whose steps keep the series' own momentum (lag-1 autocorrelation
        # of changes), with step shocks resampled from the data.
        d = np.diff(y)
        dc = d - d.mean()
        phi = float(np.clip(np.corrcoef(dc[:-1], dc[1:])[0, 1], -0.95, 0.95))
        e = dc[1:] - phi * dc[:-1]
        for i in range(n_sur):
            steps = lfilter([1.0], [1.0, -phi], rng.choice(e, size=len(d) + 100, replace=True))[100:] + d.mean()
            w = np.concatenate([[0.0], np.cumsum(steps)])
            sur[i] = _pgram(w, nfft)[1][keep]
    else:
        z = y - y.mean()
        phi = float(np.clip(np.corrcoef(z[:-1], z[1:])[0, 1], -0.99, 0.99))
        sd = z.std() * np.sqrt(1 - phi ** 2)
        for i in range(n_sur):
            x = lfilter([1.0], [1.0, -phi], rng.normal(0, sd, n + 200))
            sur[i] = _pgram(x[200:], nfft)[1][keep]

    band95 = np.percentile(sur, 95, axis=0)
    fam = float(np.percentile((sur / band95).max(axis=1), 95))
    period, power = per[keep], p[keep]
    ratio = power / band95

    idx, _ = find_peaks(ratio)
    idx = sorted(idx, key=lambda i: ratio[i], reverse=True)
    peaks = []
    for i in idx:
        if all(max(period[i], q["period"]) / min(period[i], q["period"]) >= 1.25 for q in peaks):
            peaks.append({"period": float(period[i]), "ratio": float(ratio[i]),
                          "beats_band": bool(ratio[i] > 1), "beats_family": bool(ratio[i] > fam)})
        if len(peaks) == k:
            break
    return {"period": period, "power": power, "band95": band95, "family": fam, "peaks": peaks, "n": n, "kind": kind}


def band_strength(res, lo, hi):
    """Best power/band ratio between periods lo and hi (samples)."""
    m = (res["period"] >= lo) & (res["period"] <= hi)
    return float(np.max(res["power"][m] / res["band95"][m])) if m.any() else float("nan")


def verdict_for(res):
    """'supported' if a peak clears the family-wise bar, 'mixed' if only the per-period band, else 'not supported'."""
    if any(p["beats_family"] for p in res["peaks"]):
        return "supported"
    if any(p["beats_band"] for p in res["peaks"]):
        return "mixed"
    return "not supported"


def swings(s: pd.Series, min_move: float, log=True):
    """Alternating peaks/troughs where each swing moves at least min_move (fraction if log, else level units)."""
    v = np.log(s.values) if log else np.asarray(s.values, float)
    pts = []
    trend, lo_i, hi_i, ext = None, 0, 0, 0
    for i in range(1, len(v)):
        if trend is None:
            lo_i = i if v[i] < v[lo_i] else lo_i
            hi_i = i if v[i] > v[hi_i] else hi_i
            if v[i] - v[lo_i] >= min_move:
                pts.append((lo_i, "trough")); trend, ext = "up", i
            elif v[hi_i] - v[i] >= min_move:
                pts.append((hi_i, "peak")); trend, ext = "down", i
        elif trend == "up":
            if v[i] > v[ext]:
                ext = i
            elif v[ext] - v[i] >= min_move:
                pts.append((ext, "peak")); trend, ext = "down", i
        else:
            if v[i] < v[ext]:
                ext = i
            elif v[i] - v[ext] >= min_move:
                pts.append((ext, "trough")); trend, ext = "up", i
    return [(s.index[i], k, float(s.values[i])) for i, k in pts]


def permutation_gap(values, groups, a, b, n=5000, seed=3):
    """Difference in means between group a and b, with a two-sided permutation p-value."""
    values, groups = np.asarray(values, float), np.asarray(groups)
    m = np.isin(groups, [a, b]) & np.isfinite(values)
    v, g = values[m], groups[m]
    obs = v[g == a].mean() - v[g == b].mean()
    rng = np.random.default_rng(seed)
    na = int((g == a).sum())
    diffs = np.empty(n)
    for i in range(n):
        p = rng.permutation(v)
        diffs[i] = p[:na].mean() - p[na:].mean()
    return float(obs), float(np.mean(np.abs(diffs) >= abs(obs)))


def group_test(values, groups, n=3000, seed=5):
    """Spread of group means vs. shuffled groups (permutation F-like test). Returns p-value."""
    values, groups = np.asarray(values, float), np.asarray(groups)
    m = np.isfinite(values)
    v, g = values[m], groups[m]
    labels = np.unique(g)

    def stat(gg):
        means = np.array([v[gg == l].mean() for l in labels])
        sizes = np.array([(gg == l).sum() for l in labels])
        return float(np.sum(sizes * (means - v.mean()) ** 2))

    obs = stat(g)
    rng = np.random.default_rng(seed)
    return float(np.mean([stat(rng.permutation(g)) >= obs for _ in range(n)]))


def holm(pvals):
    """Holm–Bonferroni adjusted p-values (same order as input)."""
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj


def regularity_p(times, n=5000, seed=7):
    """Are these events more evenly spaced than random? Compares the spread (CV) of gaps
    with events dropped uniformly at random between the first and last event.
    Returns (cv, p) where small p means 'more regular than chance'."""
    t = np.sort(np.asarray(times, float))
    gaps = np.diff(t)
    cv = float(gaps.std() / gaps.mean())
    rng = np.random.default_rng(seed)
    k = len(t) - 2
    sims = np.empty(n)
    for i in range(n):
        inner = np.sort(rng.uniform(t[0], t[-1], k))
        g = np.diff(np.concatenate([[t[0]], inner, [t[-1]]]))
        sims[i] = g.std() / g.mean()
    return cv, float(np.mean(sims <= cv))


def bootstrap_corr(x, y, n=5000, seed=9):
    """Correlation with a 95% bootstrap interval."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    rng = np.random.default_rng(seed)
    r = float(np.corrcoef(x, y)[0, 1])
    idx = rng.integers(0, len(x), size=(n, len(x)))
    bs = np.array([np.corrcoef(x[i], y[i])[0, 1] for i in idx])
    bs = bs[np.isfinite(bs)]
    return r, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def auroc(scores, labels):
    """Area under the ROC curve: chance that a random positive scores above a random negative."""
    s, l = np.asarray(scores, float), np.asarray(labels, bool)
    pos, neg = s[l], s[~l]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    ranks = pd.Series(np.concatenate([pos, neg])).rank().values
    return float((ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def binom_ci(k, n, z=1.96):
    """Wilson 95% interval for a proportion."""
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return float(c - h), float(c + h)


# ============================================================== regression (from research/lab.py)

def ols_nw(y: np.ndarray, X: np.ndarray, names: list[str], lags: int | None = None) -> dict:
    """OLS with Newey-West (Bartlett) standard errors. X should include a constant column if wanted."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    y, X = y[ok], X[ok]
    n, k = X.shape
    if lags is None:
        lags = int(np.floor(4 * (n / 100) ** (2 / 9)))
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = Xe[L:].T @ Xe[:-L]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv * n / max(n - k, 1)
    se = np.sqrt(np.clip(np.diag(V), 0, None))
    t = np.divide(b, se, out=np.zeros_like(b), where=se > 0)
    p = 2 * sps.t.sf(np.abs(t), df=max(n - k, 1))
    r2 = 1 - (e @ e) / max(((y - y.mean()) ** 2).sum(), 1e-300)
    return {"n": int(n), "lags": lags, "r2": float(r2),
            "coef": {nm: {"b": float(bb), "se": float(s), "t": float(tt), "p": float(pp)}
                     for nm, bb, s, tt, pp in zip(names, b, se, t, p)}}


def month_fe(days: pd.DatetimeIndex) -> np.ndarray:
    """One-hot month (year-month) fixed effects, first column dropped."""
    codes = pd.factorize(days.to_period("M"))[0]
    M = np.zeros((len(days), codes.max() + 1))
    M[np.arange(len(days)), codes] = 1
    return M[:, 1:]


def demean_by(y: np.ndarray, groups: np.ndarray) -> np.ndarray:
    """Within transformation (same as group fixed effects) for big panels."""
    s = pd.Series(y)
    return (s - s.groupby(groups).transform("mean")).values


# ============================================================== nulls

def shuffle_within_year(mask: np.ndarray, days: pd.DatetimeIndex, rng) -> np.ndarray:
    """Move the selected days to random positions within the same calendar year (keeps count per year)."""
    out = np.zeros_like(mask)
    yrs = days.year.values
    for y in np.unique(yrs):
        idx = np.where(yrs == y)[0]
        k = int(mask[idx].sum())
        if k:
            out[rng.choice(idx, k, replace=False)] = True
    return out


def shuffle_within_year_weekday(mask: np.ndarray, days: pd.DatetimeIndex, rng) -> np.ndarray:
    """Move selected days to random days of the same calendar year *and* weekday (removes weekday confounds)."""
    out = np.zeros_like(mask)
    key = days.year.values * 10 + days.weekday.values
    for k in np.unique(key[mask]):
        idx = np.where(key == k)[0]
        c = int(mask[idx].sum())
        out[rng.choice(idx, min(c, len(idx)), replace=False)] = True
    return out


def circular_shift(x: np.ndarray, rng, min_frac: float = 0.1) -> np.ndarray:
    n = len(x)
    s = int(rng.integers(int(n * min_frac), int(n * (1 - min_frac))))
    return np.roll(x, s)


def stationary_bootstrap_idx(n: int, mean_block: float, rng) -> np.ndarray:
    """Politis-Romano stationary bootstrap indices."""
    idx = np.empty(n, int)
    p = 1 / mean_block
    i = int(rng.integers(n))
    for t in range(n):
        if t == 0 or rng.random() < p:
            i = int(rng.integers(n))
        else:
            i = (i + 1) % n
        idx[t] = i
    return idx


def perm_p(real: float, null: np.ndarray, side: str = "greater") -> float:
    null = np.asarray(null)
    if side == "greater":
        k = np.sum(null >= real)
    elif side == "less":
        k = np.sum(null <= real)
    else:
        c = null.mean()
        k = np.sum(np.abs(null - c) >= abs(real - c))
    return float((k + 1) / (len(null) + 1))


def bh(p, q: float = 0.10) -> tuple[np.ndarray, np.ndarray]:
    """Benjamini-Hochberg: returns (reject mask, adjusted q-values)."""
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p)
    ranked = p[o] * m / np.arange(1, m + 1)
    qv = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(m)
    out[o] = np.minimum(qv, 1)
    return out <= q, out


def meta_random(effects, ses) -> dict:
    """DerSimonian-Laird random-effects pooled estimate."""
    e, s = np.asarray(effects, float), np.asarray(ses, float)
    w = 1 / s ** 2
    fe = np.sum(w * e) / np.sum(w)
    Q = np.sum(w * (e - fe) ** 2)
    k = len(e)
    tau2 = max(0.0, (Q - (k - 1)) / (np.sum(w) - np.sum(w ** 2) / np.sum(w))) if k > 1 else 0.0
    ws = 1 / (s ** 2 + tau2)
    re = np.sum(ws * e) / np.sum(ws)
    se = np.sqrt(1 / np.sum(ws))
    z = re / se
    return {"pooled": float(re), "se": float(se), "z": float(z), "p_two": float(2 * sps.norm.sf(abs(z))),
            "p_one_pos": float(sps.norm.sf(z)), "tau2": float(tau2), "Q": float(Q), "k": k,
            "I2": float(max(0.0, (Q - (k - 1)) / Q)) if Q > 0 else 0.0}


def bound95(effect: float, se: float) -> dict:
    """95% interval and the 'largest effect still compatible' (upper end of |effect|)."""
    lo, hi = effect - 1.96 * se, effect + 1.96 * se
    return {"lo": float(lo), "hi": float(hi), "max_abs": float(max(abs(lo), abs(hi)))}


def verdict(p_adj: float, halves_same_sign: bool, effect: float, se: float, meaningful: float,
            p_raw: float | None = None) -> str:
    """The pre-registered verdict labels."""
    b = bound95(effect, se)
    if p_adj < 0.05 and halves_same_sign and abs(effect) >= meaningful * 0.5:
        return "holds up"
    if (p_raw is not None and p_raw < 0.05) or p_adj < 0.05:
        return "partly"
    if b["max_abs"] < meaningful:
        return "ruled out"
    return "not proven"


# ============================================================== volatility

def garch_t_fit(r: np.ndarray) -> dict:
    """GARCH(1,1) with Student-t errors by maximum likelihood. r in % units, demeaned inside."""
    r = np.asarray(r, float)
    mu = r.mean()
    e = r - mu
    v0 = e.var()

    def nll(th):
        w, a, b, nu = th
        if w <= 0 or a < 0 or b < 0 or a + b >= 0.9999 or nu <= 2.05:
            return 1e12
        h = _garch_h(e, w, a, b, v0)
        z2 = e ** 2 / h
        ll = (sps.t.logpdf(np.sqrt(z2 * nu / (nu - 2)), nu) + 0.5 * np.log(nu / (nu - 2)) - 0.5 * np.log(h))
        return -ll.sum()

    best = None
    for x0 in ([v0 * 0.05, 0.08, 0.9, 8], [v0 * 0.02, 0.05, 0.93, 6], [v0 * 0.1, 0.12, 0.85, 10]):
        r_ = optimize.minimize(nll, x0, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-7, "fatol": 1e-7})
        if best is None or r_.fun < best.fun:
            best = r_
    w, a, b, nu = best.x
    return {"mu": float(mu), "omega": float(w), "alpha": float(a), "beta": float(b), "nu": float(nu), "nll": float(best.fun)}


def garch_filter(r: np.ndarray, th: dict, h0: float | None = None) -> np.ndarray:
    """One-step-ahead conditional variance h[t] (known at t-1) for given parameters."""
    e = np.asarray(r, float) - th["mu"]
    return _garch_h(e, th["omega"], th["alpha"], th["beta"], h0 if h0 is not None else e.var())


def _garch_h(e: np.ndarray, w: float, a: float, b: float, h0: float) -> np.ndarray:
    """h[0] = h0; h[t] = w + a e[t-1]^2 + b h[t-1], as a linear filter (fast)."""
    from scipy.signal import lfilter
    x = np.empty(len(e))
    x[0] = h0
    x[1:] = w + a * e[:-1] ** 2
    return lfilter([1.0], [1.0, -b], x)


def garch_walk_forward(r: pd.Series, min_years: int = 4, refit: str = "Y") -> pd.Series:
    """Out-of-sample conditional variance: parameters refit at each year start on all prior data, then filtered
    through the year. Returns h (variance, % units) aligned with r; NaN for the burn-in."""
    x = r.values * 100
    days = r.index
    h = np.full(len(x), np.nan)
    years = sorted(set(days.year))
    first = days[0].year + min_years
    for y in years:
        if y < first:
            continue
        tr = days.year < y
        th = garch_t_fit(x[tr])
        hh = garch_filter(x[: np.where(days.year <= y)[0][-1] + 1], th)
        sel = days.year == y
        h[sel] = hh[np.where(sel)[0]]
    return pd.Series(h, index=days)


# ============================================================== performance

def sharpe(r: np.ndarray, rf: np.ndarray | float = 0.0, ppy: int = 252) -> float:
    x = np.asarray(r) - rf
    s = x.std(ddof=1)
    return float(x.mean() / s * np.sqrt(ppy)) if s > 0 else 0.0


def max_drawdown(r: np.ndarray) -> float:
    w = np.cumprod(1 + np.asarray(r))
    peak = np.maximum.accumulate(w)
    return float((w / peak - 1).min())


def deflated_sharpe(sr_daily: float, n_obs: int, skew: float, kurt: float, n_trials: int, var_trials_sr: float) -> float:
    """Bailey & Lopez de Prado (2014). sr_daily: per-period Sharpe of the chosen strategy; var_trials_sr: variance of
    per-period Sharpe across trials. Returns the probability that the true Sharpe exceeds the luck benchmark."""
    g = 0.5772156649
    e = np.e
    sr0 = np.sqrt(var_trials_sr) * ((1 - g) * sps.norm.ppf(1 - 1 / n_trials) + g * sps.norm.ppf(1 - 1 / (n_trials * e)))
    num = (sr_daily - sr0) * np.sqrt(n_obs - 1)
    den = np.sqrt(1 - skew * sr_daily + (kurt - 1) / 4 * sr_daily ** 2)
    return float(sps.norm.cdf(num / den))
