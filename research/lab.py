"""Shared toolkit for the ten expansions (research/PREREGISTRATION.md).

Data: Yahoo daily OHLCV (cached in data/), the repo's monthly Nifty valuation (research/out/multi_year.json),
India's policy rate (BIS). Calendars: NSE/BSE monthly and weekly expiries with every rule change, world option
expiries, turn-of-month positions. Statistics: OLS with Newey-West errors, structure-keeping nulls (within-year
shuffles, circular shifts, stationary bootstrap), GARCH(1,1)-t, Benjamini-Hochberg, random-effects meta-analysis,
Sharpe and deflated Sharpe, a 95% bound for "how big could an effect still be".
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "research" / "out"
UA = {"User-Agent": "Mozilla/5.0"}


# ============================================================== data

def ohlcv(symbol: str, start: str = "1990-01-01", max_age_h: float = 24) -> pd.DataFrame:
    """Daily open/high/low/close/volume from Yahoo's chart API, cached as data/ohlcv_<sym>.csv."""
    DATA.mkdir(exist_ok=True)
    safe = symbol.strip("^").lower().replace("=", "_").replace(".", "_").replace("-", "_")
    f = DATA / f"ohlcv_{safe}.csv"
    if f.exists() and time.time() - f.stat().st_mtime < max_age_h * 3600:
        d = pd.read_csv(f, parse_dates=["date"], index_col="date")
        return d[(d.index >= start) & (d.index < pd.Timestamp.now().normalize())]
    p1 = int(pd.Timestamp("1950-01-01").timestamp())  # always cache the full history; callers filter by start
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
           f"?period1={p1}&period2={int(time.time())}&interval=1d")
    last = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                js = json.load(r)
            break
        except Exception as e:  # rate limits: back off and retry, then fall back to stale cache
            last = e
            time.sleep(3)
    else:
        if f.exists():
            return pd.read_csv(f, parse_dates=["date"], index_col="date")
        raise last
    res = js["chart"]["result"][0]
    if "timestamp" not in res:
        raise ValueError(f"no data for {symbol}")
    tz = res["meta"].get("exchangeTimezoneName", "UTC")
    idx = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(tz).tz_localize(None).normalize()
    q = res["indicators"]["quote"][0]
    d = pd.DataFrame({k: q.get(k) for k in ("open", "high", "low", "close", "volume")}, index=idx, dtype=float)
    d.index.name = "date"
    d = d.dropna(subset=["close"])
    d = d[~d.index.duplicated(keep="last")].sort_index()
    # Yahoo sometimes carries a stale last row with zero volume on holidays; keep it, but drop exact repeats of the
    # previous close on non-trading placeholder days (weekends) only.
    d = d[d.index.dayofweek < 5]
    # Drop today's row: during market hours it is an unfinished day (volume 0, close = last trade).
    d = d[d.index < pd.Timestamp.now().normalize()]
    d.to_csv(f)
    return d[d.index >= start]


def close(symbol: str, start: str = "1990-01-01") -> pd.Series:
    return ohlcv(symbol, start)["close"]


def nifty() -> pd.Series:
    """Nifty 50 daily closes (Yahoo, Sep 2007-). Earlier Yahoo rows are sparse and unreliable."""
    s = close("^NSEI")
    return s[s.index >= "2007-09-17"]


def sensex() -> pd.Series:
    s = close("^BSESN")
    return s[s.index >= "1997-07-01"]


def logret(px: pd.Series) -> pd.Series:
    return np.log(px).diff().dropna()


def monthly_valuation() -> pd.DataFrame:
    """Month-end Nifty level, P/B, P/E, dividend yield from 1990 (NSE data saved in multi_year.json)."""
    m = json.loads((OUT / "multi_year.json").read_text())
    idx = pd.PeriodIndex(m["charts"]["dates"], freq="M").to_timestamp(how="end").normalize()
    df = pd.DataFrame({"level": m["charts"]["level"]}, index=idx)
    for s in m["signals"]:
        if s["name"] in ("P/B", "P/E", "Dividend yield"):
            df[{"P/B": "pb", "P/E": "pe", "Dividend yield": "dy"}[s["name"]]] = s["series"]
    return df.astype(float)


def india_policy_rate() -> pd.Series:
    """RBI policy rate, monthly (BIS cbpol), % a year. Forward-filled to daily by callers."""
    d = pd.read_csv(DATA / "bis_cbpol.csv")
    cols = {c.lower(): c for c in d.columns}
    # The cached BIS file is long format; find the India series.
    if "ref_area" in cols:
        d = d[d[cols["ref_area"]] == "IN"]
        t = pd.to_datetime(d[cols["time_period"]])
        v = pd.to_numeric(d[cols["obs_value"]], errors="coerce")
        return pd.Series(v.values, index=t).sort_index().dropna()
    raise ValueError("unexpected BIS file layout: " + ",".join(d.columns[:8]))


# ============================================================== calendars

def on_or_before(days: pd.DatetimeIndex, d) -> int:
    return int(days.searchsorted(pd.Timestamp(d), side="right") - 1)


def on_or_after(days: pd.DatetimeIndex, d) -> int:
    return int(days.searchsorted(pd.Timestamp(d), side="left"))


def _last_weekday(p: pd.Period, wd: int) -> pd.Timestamp:
    end = p.end_time.normalize()
    return end - pd.Timedelta(days=(end.weekday() - wd) % 7)


def _nth_weekday(p: pd.Period, wd: int, n: int) -> pd.Timestamp:
    first = p.start_time.normalize()
    return first + pd.Timedelta(days=(wd - first.weekday()) % 7 + 7 * (n - 1))


def _snap_back(days: pd.DatetimeIndex, d: pd.Timestamp, p: pd.Period | None = None) -> int | None:
    """Expiry on a holiday moves to the previous trading day (within the same month if p given)."""
    i = on_or_before(days, d)
    if i < 0:
        return None
    if p is not None and days[i].to_period("M") != p:
        return None
    return i


NSE_TUESDAY = pd.Timestamp("2025-09-01")


def nse_monthly_rule(p: pd.Period, phantom_thursday: bool = False) -> pd.Timestamp:
    """Nifty monthly expiry: last Thursday until Aug 2025, last Tuesday from Sep 2025.
    phantom_thursday=True keeps the old rule forever (the counterfactual)."""
    if phantom_thursday or p.start_time < NSE_TUESDAY:
        return _last_weekday(p, 3)
    return _last_weekday(p, 1)


def nse_monthly_expiries(days: pd.DatetimeIndex, phantom_thursday: bool = False, start="2000-06-01") -> list[int]:
    out = []
    for p in pd.period_range(max(days[0], pd.Timestamp(start)), days[-1], freq="M"):
        i = _snap_back(days, nse_monthly_rule(p, phantom_thursday), p)
        if i is not None:
            out.append(i)
    return out


def nifty_weekly_expiries(days: pd.DatetimeIndex, phantom_thursday: bool = False) -> list[int]:
    """Nifty weekly options: first expiry 14 Feb 2019, Thursdays; Tuesdays from 2 Sep 2025.
    Monthly expiry weeks are included (the monthly contract expires that day)."""
    out = []
    d = pd.Timestamp("2019-02-14")
    while d <= days[-1]:
        wd_day = d
        if not phantom_thursday and d >= NSE_TUESDAY:
            wd_day = d - pd.Timedelta(days=2)  # Tuesday of the same week
        i = on_or_before(days, wd_day)
        if i >= 0 and (days[i] >= wd_day - pd.Timedelta(days=3)):
            out.append(i)
        d += pd.Timedelta(days=7)
    return sorted(set(out))


def banknifty_weekly_expiries(days: pd.DatetimeIndex, phantom_thursday: bool = False) -> list[int]:
    """Bank Nifty weekly options: Thursdays from 2 Jun 2016; Wednesdays from 6 Sep 2023; last weekly 13 Nov 2024."""
    out = []
    d = pd.Timestamp("2016-06-02")
    while d <= min(days[-1], pd.Timestamp("2024-11-14")):
        x = d if (phantom_thursday or d < pd.Timestamp("2023-09-04")) else d - pd.Timedelta(days=1)
        i = on_or_before(days, x)
        if i >= 0 and days[i] >= x - pd.Timedelta(days=3):
            out.append(i)
        d += pd.Timedelta(days=7)
    return sorted(set(out))


def world_expiry(days: pd.DatetimeIndex, rule: str, start=None) -> list[int]:
    """Monthly index-option expiry by market rule. rule: '3fri','2fri','2thu','3wed','3thu','hk' (2nd-last
    business day), 'br' (Wednesday closest to the 15th; Ibovespa options), 'nse', 'none'."""
    if rule == "none":
        return []
    if rule == "nse":
        return nse_monthly_expiries(days)
    out = []
    s = pd.Timestamp(start) if start else days[0]
    for p in pd.period_range(s, days[-1], freq="M"):
        if rule == "hk":
            ids = np.where(days.to_period("M") == p)[0]
            if len(ids) >= 2:
                out.append(int(ids[-2]))
            continue
        if rule == "br":
            mid = p.start_time.normalize() + pd.Timedelta(days=14)
            cands = [mid + pd.Timedelta(days=k) for k in range(-3, 4)]
            d = [c for c in cands if c.weekday() == 2][0]
        else:
            n, wd = int(rule[0]), {"fri": 4, "thu": 3, "wed": 2}[rule[1:]]
            d = _nth_weekday(p, wd, n)
        i = _snap_back(days, d, p)
        if i is not None:
            out.append(i)
    return out


def month_position(days: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """For each day: trading-day number from the start of its month (1, 2, ...) and from the end (-1 = last day)."""
    ym = days.to_period("M")
    s = pd.Series(np.arange(len(days)), index=days)
    first = s.groupby(ym).rank(method="first").values.astype(int)
    last = -(s.groupby(ym).rank(method="first", ascending=False).values.astype(int))
    return first, last


def tom_mask(days: pd.DatetimeIndex, before: int = 1, after: int = 3) -> np.ndarray:
    """Turn of month: last `before` trading days of a month and first `after` of the next."""
    f, l = month_position(days)
    return (l >= -before) | (f <= after)


def days_after(n: int, events: list[int], k_lo: int, k_hi: int) -> np.ndarray:
    """Boolean mask of days event+k_lo .. event+k_hi."""
    m = np.zeros(n, bool)
    for e in events:
        a, b = e + k_lo, e + k_hi
        if b < 0 or a >= n:
            continue
        m[max(a, 0):min(b, n - 1) + 1] = True
    return m


def rel_to_event(n: int, events: list[int], lo: int = -10, hi: int = 10) -> np.ndarray:
    """For each day, signed distance to the nearest event within [lo, hi]; NaN otherwise."""
    out = np.full(n, np.nan)
    best = np.full(n, np.inf)
    for e in events:
        for k in range(lo, hi + 1):
            j = e + k
            if 0 <= j < n and abs(k) < best[j]:
                best[j] = abs(k)
                out[j] = k
    return out


# ============================================================== regression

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
    p = 2 * stats.t.sf(np.abs(t), df=max(n - k, 1))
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


def holm(p) -> list[float]:
    p = np.asarray(p, float)
    o = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(o):
        run = max(run, (m - r) * p[i])
        adj[i] = min(1.0, run)
    return adj.tolist()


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
    return {"pooled": float(re), "se": float(se), "z": float(z), "p_two": float(2 * stats.norm.sf(abs(z))),
            "p_one_pos": float(stats.norm.sf(z)), "tau2": float(tau2), "Q": float(Q), "k": k,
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
        ll = (stats.t.logpdf(np.sqrt(z2 * nu / (nu - 2)), nu) + 0.5 * np.log(nu / (nu - 2)) - 0.5 * np.log(h))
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
    sr0 = np.sqrt(var_trials_sr) * ((1 - g) * stats.norm.ppf(1 - 1 / n_trials) + g * stats.norm.ppf(1 - 1 / (n_trials * e)))
    num = (sr_daily - sr0) * np.sqrt(n_obs - 1)
    den = np.sqrt(1 - skew * sr_daily + (kurt - 1) / 4 * sr_daily ** 2)
    return float(stats.norm.cdf(num / den))


def save(name: str, obj) -> Path:
    OUT.mkdir(exist_ok=True)
    f = OUT / f"{name}.json"

    def conv(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return None if not np.isfinite(o) else float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (pd.Timestamp,)):
            return o.strftime("%Y-%m-%d")
        if isinstance(o, float) and not np.isfinite(o):
            return None
        raise TypeError(type(o))

    f.write_text(json.dumps(obj, indent=1, default=conv, allow_nan=False) if False else
                 json.dumps(_clean(obj), indent=1, default=conv))
    return f


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, float) and not np.isfinite(o):
        return None
    if isinstance(o, np.floating):
        return None if not np.isfinite(o) else round(float(o), 6)
    if isinstance(o, float):
        return round(o, 6)
    return o
