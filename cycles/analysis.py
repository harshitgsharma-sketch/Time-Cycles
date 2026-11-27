"""Cycle analysis on weekly log prices.

Everything works in weeks. The key idea (area 1): a random walk already has
lots of slow "wiggle", so a cycle only counts if its spectral power beats what
random walks with the same returns produce.
"""
import numpy as np
import pandas as pd
from scipy.signal import find_peaks, lfilter, periodogram

# Hurst's nominal cycle lengths, in weeks.
NOMINAL = [
    {"key": "20w", "label": "20-week", "weeks": 20},
    {"key": "40w", "label": "40-week", "weeks": 40},
    {"key": "18m", "label": "18-month", "weeks": 78},
    {"key": "54m", "label": "54-month", "weeks": 234},
]

MIN_PERIOD = 8          # shortest cycle we look at, in weeks
PAD = 8                 # zero-padding factor for a smoother spectrum
TOL = 0.15              # a predicted low "hits" if within 15% of a cycle length
PROJECT_WEEKS = 52


# ---------------------------------------------------------------- helpers

def weekly_log(close: pd.Series) -> pd.Series:
    return np.log(close.resample("W-FRI").last().dropna())


def _detrend(y: np.ndarray) -> np.ndarray:
    t = np.arange(len(y))
    return y - np.polyval(np.polyfit(t, y, 1), t)


def _power(y: np.ndarray, nfft: int):
    f, p = periodogram(_detrend(y), window="hann", detrend=False, nfft=nfft)
    return f, p


def _rnd(a, nd=5):
    return [None if not np.isfinite(v) else round(float(v), nd) for v in a]


def _dates(idx):
    return [d.strftime("%Y-%m-%d") for d in idx]


# --------------------------------------------------------------- spectrum

def spectrum(y: np.ndarray, n_surrogates: int = 1000, seed: int = 7):
    """Periodogram of detrended log price vs. a random-walk noise band.

    Surrogates are bootstrap-resampled weekly returns, cumulated into random
    walks and analysed the same way. Returns periods (weeks), power, and the
    50th / 95th percentile of surrogate power at each period.
    """
    n = len(y)
    nfft = PAD * n
    f, p = _power(y, nfft)
    keep = (f > 0) & (1 / np.where(f > 0, f, np.inf) >= MIN_PERIOD) & (f >= 3.0 / n)
    f, p = f[keep], p[keep]

    # Random walks that keep the series' own momentum (lag-1 autocorrelation of
    # weekly changes), with shocks resampled from the data. Same model as cycles/stats.py.
    rng = np.random.default_rng(seed)
    r = np.diff(y)
    rc = r - r.mean()
    phi = float(np.clip(np.corrcoef(rc[:-1], rc[1:])[0, 1], -0.95, 0.95))
    e = rc[1:] - phi * rc[:-1]
    sur = np.empty((n_surrogates, keep.sum()))
    for i in range(n_surrogates):
        steps = lfilter([1.0], [1.0, -phi], rng.choice(e, size=len(r) + 100, replace=True))[100:] + r.mean()
        walk = np.concatenate([[0.0], np.cumsum(steps)])
        sur[i] = _power(walk, nfft)[1][keep]

    band95 = np.percentile(sur, 95, axis=0)
    return {
        "period": 1.0 / f,
        "power": p,
        "band50": np.percentile(sur, 50, axis=0),
        "band95": band95,
        # Strict bar: how far above the band the single highest random peak reaches 95% of the time.
        "family": np.full(1, np.percentile((sur / band95).max(axis=1), 95)),
    }


def strongest_cycles(spec: dict, max_period: float, k: int = 3):
    """Up to k spectral peaks (period <= max_period), ranked by power / 95% band.

    Returns (list of peaks, whether any clears the strict bar).
    """
    period, ratio = spec["period"], spec["power"] / spec["band95"]
    bar = float(spec["family"][0])
    ok = period <= max_period
    idx, _ = find_peaks(np.where(ok, ratio, 0.0))
    idx = [i for i in idx if ok[i]]
    idx.sort(key=lambda i: ratio[i], reverse=True)

    chosen = []
    for i in idx:
        if all(max(period[i], c) / min(period[i], c) >= 1.3 for c in (period[j] for j in chosen)):
            chosen.append(i)
        if len(chosen) == k:
            break
    sig = [i for i in chosen if ratio[i] > bar]
    peaks = [{"period": float(period[i]), "ratio": float(ratio[i]), "significant": bool(ratio[i] > bar),
              "beats_band": bool(ratio[i] > 1)} for i in chosen]
    return peaks, bool(sig)


def nominal_strength(spec: dict, weeks: float) -> float:
    """Best power / 95%-band ratio within -20%/+25% of a nominal period."""
    m = (spec["period"] >= 0.8 * weeks) & (spec["period"] <= 1.25 * weeks)
    if not m.any():
        return float("nan")
    return float(np.max(spec["power"][m] / spec["band95"][m]))


# ------------------------------------------------------------ cycle lows

def cycle_lows(y: np.ndarray, weeks: float) -> np.ndarray:
    """Indices of price lows spaced roughly one cycle apart."""
    s = pd.Series(y)
    prom = 0.5 * np.nanstd(s.diff(int(weeks)).values)
    idx, _ = find_peaks(-y, distance=max(2, int(0.65 * weeks)), prominence=prom)
    # A low only counts once a quarter of a cycle has passed after it.
    return idx[idx <= len(y) - 1 - max(4, 0.25 * weeks)]


# -------------------------------------------------------------- composite

def fit_sines(y: np.ndarray, periods, t_out: np.ndarray):
    """Least-squares fit of sinusoids to detrended y; evaluate at t_out."""
    t = np.arange(len(y))
    resid = _detrend(y)

    def design(tt):
        cols = [np.ones_like(tt, dtype=float)]
        for P in periods:
            w = 2 * np.pi * tt / P
            cols += [np.cos(w), np.sin(w)]
        return np.column_stack(cols)

    beta, *_ = np.linalg.lstsq(design(t), resid, rcond=None)
    fitted = design(t) @ beta
    r2 = 1 - np.sum((resid - fitted) ** 2) / np.sum((resid - resid.mean()) ** 2)
    return resid, fitted, design(t_out) @ beta, float(r2)


# --------------------------------------------------------------- backtest

def backtest(y: np.ndarray, split_frac: float = 0.7, n_random: int = 2000, seed: int = 11):
    """Fit cycles on the first 70%, predict lows in the rest, score vs. chance."""
    n = len(y)
    split = int(n * split_frac)
    L = n - split
    spec = spectrum(y[:split], n_surrogates=400, seed=seed)
    # Only test cycles that repeat at least 4 times in the test window.
    peaks, sig = strongest_cycles(spec, max_period=min(split / 3, L / 4))
    if not peaks:
        return None
    periods = [p["period"] for p in peaks]
    p_main = peaks[0]["period"]

    t_ext = np.arange(split - int(p_main), n + int(p_main))
    _, _, comp, _ = fit_sines(y[:split], periods, t_ext)
    pred = find_peaks(-comp, distance=max(2, int(0.65 * p_main)))[0] + t_ext[0] - split  # relative to split

    actual = cycle_lows(y[split:], p_main)
    tol = TOL * p_main

    def hit_rate(pr):
        pr = pr[(pr >= -tol) & (pr < L + tol)]
        if len(actual) == 0 or len(pr) == 0:
            return 0.0
        return float(np.mean([np.min(np.abs(pr - a)) <= tol for a in actual]))

    observed = hit_rate(pred)
    rng = np.random.default_rng(seed)
    rand = np.array([hit_rate(pred + rng.uniform(-p_main / 2, p_main / 2)) for _ in range(n_random)])

    in_window = pred[(pred >= 0) & (pred < L)]
    return {
        "split_index": split,
        "periods": [round(p, 1) for p in periods],
        "main_period": round(p_main, 1),
        "significant_in_sample": sig,
        "tolerance_weeks": round(tol, 1),
        "actual_lows": actual.tolist(),
        "predicted_lows": in_window.tolist(),
        "hit_rate": observed,
        "random_hit_rate": float(rand.mean()),
        "p_value": float(np.mean(rand >= observed)),
        "enough_lows": bool(len(actual) >= 4),
    }


# ------------------------------------------------------------------- main

def analyze(close: pd.Series, name: str) -> dict:
    wl = weekly_log(close)
    y = wl.values
    n = len(y)
    idx = wl.index

    spec = spectrum(y)
    peaks, sig = strongest_cycles(spec, max_period=n / 3)

    # Status table + lows for each nominal cycle.
    nominal = []
    for c in NOMINAL:
        lows = cycle_lows(y, c["weeks"])
        gaps = np.diff(lows)
        row = {**c, "low_dates": _dates(idx[lows]), "low_index": lows.tolist(),
               "strength": nominal_strength(spec, c["weeks"])}
        if len(gaps) >= 2:
            med, sd = float(np.median(gaps)), float(np.std(gaps))
            since = int(n - 1 - lows[-1])
            last = idx[lows[-1]]
            row.update({
                "count": int(len(lows)),
                "median_gap": med,
                "gap_sd": sd,
                "last_low": last.strftime("%Y-%m-%d"),
                "weeks_since": since,
                "pct_through": since / med,
                "next_from": (last + pd.Timedelta(weeks=max(med - sd, 0))).strftime("%Y-%m-%d"),
                "next_to": (last + pd.Timedelta(weeks=med + sd)).strftime("%Y-%m-%d"),
            })
        nominal.append(row)

    # Composite of the strongest cycles, projected forward.
    periods = [p["period"] for p in peaks]
    t_out = np.arange(n, n + PROJECT_WEEKS)
    resid, fitted, proj, r2 = fit_sines(y, periods, t_out)
    future = pd.date_range(idx[-1] + pd.Timedelta(weeks=1), periods=PROJECT_WEEKS, freq="W-FRI")
    show = min(n, 312)  # last ~6 years

    bt = backtest(y)

    return {
        "name": name,
        "as_of": idx[-1].strftime("%Y-%m-%d"),
        "start": idx[0].strftime("%Y-%m-%d"),
        "weeks": n,
        "dates": _dates(idx),
        "close": _rnd(np.exp(y), 2),
        "spectrum": {k: _rnd(v, 6) for k, v in spec.items()},
        "peaks": peaks,
        "peaks_significant": sig,
        "nominal": nominal,
        "composite": {
            "dates": _dates(idx[-show:]),
            "detrended": _rnd(resid[-show:]),
            "fit": _rnd(fitted[-show:]),
            "future_dates": _dates(future),
            "projection": _rnd(proj),
            "periods": [round(p, 1) for p in periods],
            "r2": r2,
        },
        "backtest": bt,
    }
