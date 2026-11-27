"""Shared statistics: spectral tests against noise, turning points, simple permutation tests."""
import numpy as np
import pandas as pd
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
