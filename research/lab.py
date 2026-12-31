"""Shared toolkit for the ten expansions (research/PREREGISTRATION.md).

Data: Yahoo daily OHLCV (cached in data/), the repo's monthly Nifty valuation (research/out/multi_year.json),
India's policy rate (BIS). Calendars: NSE/BSE monthly and weekly expiries with every rule change, world option
expiries, turn-of-month positions. Statistics: OLS with Newey-West errors, structure-keeping nulls (within-year
shuffles, circular shifts, stationary bootstrap), GARCH(1,1)-t, Benjamini-Hochberg, random-effects meta-analysis,
Sharpe and deflated Sharpe, a 95% bound for "how big could an effect still be".
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from cycles import provenance  # noqa: E402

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
        provenance.note_read(f)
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
            provenance.note_read(f)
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
    provenance.record(f, url)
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


# ============================================================== statistics (live in cycles/stats.py)

from cycles.stats import (  # noqa: E402,F401  re-exported for the research scripts
    ols_nw,
    month_fe,
    demean_by,
    shuffle_within_year,
    shuffle_within_year_weekday,
    circular_shift,
    stationary_bootstrap_idx,
    perm_p,
    bh,
    meta_random,
    bound95,
    verdict,
    garch_t_fit,
    garch_filter,
    _garch_h,
    garch_walk_forward,
    sharpe,
    max_drawdown,
    deflated_sharpe,
)
from cycles.stats import holm as _holm  # noqa: E402


def holm(p) -> list[float]:
    """Holm-adjusted p-values as a list (cycles.stats.holm returns an array)."""
    return _holm(p).tolist()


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
