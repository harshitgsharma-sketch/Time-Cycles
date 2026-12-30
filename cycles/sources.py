"""Fetchers for every dataset the areas use. All downloads are cached in data/.

Sources (all free):
  Yahoo Finance chart API · Robert Shiller's datasets (shillerdata.com) · BIS stats API ·
  World Bank API and Pink Sheet · Our World in Data grapher CSVs · OECD SDMX API (industrial production) ·
  SILSO sunspots · NOAA PSL climate indices · FRED API (US M2, credit spreads; only with FRED_API_KEY set)

Shiller's and the World Bank's files move to a new address with each update, so their fetchers read the current
link from the official page and fall back to the last known address.
"""
import csv
import io
import json
import os
import re
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

from . import provenance
from .data import DATA_DIR, fetch_daily

UA = {"User-Agent": "Mozilla/5.0"}
DAY = 86400
REFRESH = False  # set by run.py --refresh
LOG = {}  # dataset label -> last date covered; run.py snapshots this per area for freshness badges


def _log(label, end):
    """end: a date, or a year number (annual data, logged as 31 Dec of that year)."""
    if isinstance(end, (int, np.integer, float, np.floating)):
        end = pd.Timestamp(int(end), 12, 31)
    LOG[label] = pd.Timestamp(end).strftime("%Y-%m-%d")


def _get(url: str, name: str, max_age: float = 7 * DAY) -> bytes:
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / name
    if path.exists() and not REFRESH and time.time() - path.stat().st_mtime < max_age:
        body = path.read_bytes()
        provenance.note_read(path, body)
        return body
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            body = r.read()
        if not body:
            raise ValueError("empty response")
        path.write_bytes(body)
        provenance.record(path, url, body)
        return body
    except Exception:
        if path.exists():  # stale cache beats nothing
            body = path.read_bytes()
            provenance.note_read(path, body)
            return body
        raise


def _find_link(page: str, pattern: str, name: str, fallback: str) -> str:
    """The current download address on an official page (cached a week); `fallback` if the page can't be read."""
    try:
        html = _get(page, name).decode("utf-8", "replace")
        m = re.search(pattern, html)
        if m:
            url = m.group(0).replace("&amp;", "&")
            return "https:" + url if url.startswith("//") else url
    except Exception:
        pass
    return fallback


# ------------------------------------------------------------------ Yahoo

def yahoo_daily(symbol: str, start: str = "2000-01-01") -> pd.Series:
    s = fetch_daily(symbol, start=start, refresh=REFRESH)
    _log(f"Yahoo {symbol}", s.index[-1])
    return s


def yahoo_monthly(symbol: str, start: str = "1950-01-01") -> pd.Series:
    """Month-end closes built from daily data (Yahoo's own monthly feed has gaps)."""
    d = yahoo_daily(symbol, start=start)
    return d.resample("MS").last().dropna()


# ---------------------------------------------------------------- Shiller

def shiller_monthly() -> pd.DataFrame:
    """US stocks, CPI and rates monthly since 1871 (Shiller, ie_data.xls)."""
    url = _find_link("https://shillerdata.com/", r"//img1\.wsimg\.com/[^\"']*/ie_data\.xls[^\"']*", "shillerdata.html",
                     "http://www.econ.yale.edu/~shiller/data/ie_data.xls")
    _get(url, "shiller_ie_data.xls", 30 * DAY)
    d = pd.read_excel(DATA_DIR / "shiller_ie_data.xls", sheet_name="Data", header=None, skiprows=8)
    d = d.iloc[:, [0, 1, 2, 3, 4, 6, 7, 9]]
    d.columns = ["date", "price", "div", "earn", "cpi", "gs10", "real_price", "real_tr"]
    d = d[pd.to_numeric(d["date"], errors="coerce").notna()].copy()
    yr = d["date"].astype(float)
    year = np.floor(yr).astype(int)
    month = np.round((yr - year) * 100).astype(int).clip(1, 12)
    d.index = pd.to_datetime({"year": year, "month": month, "day": 1})
    d = d.drop(columns="date").apply(pd.to_numeric, errors="coerce")
    # CAPE: real price / 10-year average real earnings
    real_e = d["earn"] * d["cpi"].iloc[-1] / d["cpi"]
    d["cape"] = d["real_price"] / real_e.rolling(120).mean()
    _log("Shiller US stocks, CPI, rates", d["price"].dropna().index[-1])
    return d


def shiller_home_annual() -> pd.DataFrame:
    """US real home price index since 1890, annual (Shiller, Fig3-1.xls)."""
    url = _find_link("https://shillerdata.com/", r"//img1\.wsimg\.com/[^\"']*/Fig3-1[^\"']*\.xls[^\"']*", "shillerdata.html",
                     "http://www.econ.yale.edu/~shiller/data/Fig3-1.xls")
    _get(url, "shiller_home.xls", 30 * DAY)
    d = pd.read_excel(DATA_DIR / "shiller_home.xls", header=None, skiprows=7)
    s = pd.DataFrame({"t": pd.to_numeric(d[0], errors="coerce"), "real_home": pd.to_numeric(d[1], errors="coerce")}).dropna()
    s["year"] = np.floor(s["t"]).astype(int)
    out = s.groupby("year")["real_home"].mean().to_frame()
    _log("Shiller US home prices", int(np.floor(s["t"].max())))
    return out


# -------------------------------------------------------------------- BIS

def bis(flow: str, version: str, key: str, name: str) -> pd.DataFrame:
    raw = _get(f"https://stats.bis.org/api/v2/data/dataflow/BIS/{flow}/{version}/{key}?format=csv", name)
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    df = pd.DataFrame(rows)
    df["value"] = pd.to_numeric(df["OBS_VALUE"], errors="coerce")
    tp = df["TIME_PERIOD"].str.replace(r"-Q(\d)", lambda m: f"-{(int(m.group(1)) - 1) * 3 + 1:02d}", regex=True)
    df["date"] = pd.to_datetime(tp, format="mixed")
    _log(f"BIS {flow}", df.loc[df["value"].notna(), "date"].max())
    return df


# ------------------------------------------------------------- World Bank

def worldbank(indicator: str, countries=("USA", "IND", "JPN", "CHN")) -> pd.DataFrame:
    url = (f"https://api.worldbank.org/v2/country/{';'.join(countries)}/indicator/{indicator}"
           "?format=json&per_page=5000&date=1960:2030")
    tag = "" if tuple(countries) == ("USA", "IND", "JPN", "CHN") else "_" + "-".join(countries)
    data = json.loads(_get(url, f"wb_{indicator}{tag}.json"))[1]
    df = pd.DataFrame([{"country": r["countryiso3code"], "year": int(r["date"]), "value": r["value"]} for r in data])
    out = df.dropna().pivot(index="year", columns="country", values="value").sort_index()
    _log(f"World Bank {indicator}", int(out.index.max()))
    return out


def pinksheet_indices() -> pd.DataFrame:
    """World Bank commodity price indices, nominal USD, monthly since 1960."""
    url = _find_link("https://www.worldbank.org/en/research/commodity-markets",
                     r"https://thedocs\.worldbank\.org/[^\"']*CMO-Historical-Data-Monthly\.xlsx", "wb_commodity_markets.html",
                     "https://thedocs.worldbank.org/en/doc/5d903e848db1d1b83e0ec8f744e55570-0350012021/related/CMO-Historical-Data-Monthly.xlsx")
    _get(url, "wb_pinksheet.xlsx", 30 * DAY)
    d = pd.read_excel(DATA_DIR / "wb_pinksheet.xlsx", sheet_name="Monthly Indices", header=None)
    labels = {}
    for c in range(1, d.shape[1]):
        txt = " ".join(str(v) for v in d.iloc[4:9, c] if isinstance(v, str)).replace("*", "").strip()
        if txt:
            labels[c] = txt
    body = d[d[0].astype(str).str.match(r"^\d{4}M\d{2}$")]
    out = pd.DataFrame({labels[c]: pd.to_numeric(body[c], errors="coerce") for c in labels})
    out.index = pd.to_datetime(body[0].str.replace("M", "-") + "-01")
    _log("World Bank commodity prices", out.dropna(how="all").index[-1])
    return out


# ------------------------------------------------------------------- OWID

def owid(slug: str) -> pd.DataFrame:
    raw = _get(f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true", f"owid_{slug}.csv")
    df = pd.read_csv(io.BytesIO(raw))
    _log(f"Our World in Data: {slug}", int(df["year"].max()))
    return df


# -------------------------------------------------------------------- OECD

OECD_IP = ("USA", "JPN", "DEU", "GBR", "FRA", "ITA", "CAN")


def oecd_ip_us() -> pd.Series:
    """US industrial production index, monthly since 1919 (OECD)."""
    return oecd_ip("USA")


def oecd_ip(country: str) -> pd.Series:
    """Industrial production (total industry, volume index 2015=100, seasonally adjusted), monthly, from OECD's
    SDMX API. It replaces the DBnomics copy of OECD DP_LIVE, which stopped in late 2023; the two agree closely
    (monthly growth correlation 0.98-0.9998 over the overlap). country = ISO3, e.g. 'JPN'."""
    group = OECD_IP if country in OECD_IP else (country,)
    raw = _get("https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_INDSERV,/"
               f"{'+'.join(group)}.M.PRVM.IX.BTE.Y...?dimensionAtObservation=AllDimensions&format=csvfile",
               "oecd_ip_sdmx.csv" if group == OECD_IP else f"oecd_ip_sdmx_{country.lower()}.csv")
    df = pd.read_csv(io.BytesIO(raw))
    df = df[df["REF_AREA"] == country]
    s = pd.Series(pd.to_numeric(df["OBS_VALUE"], errors="coerce").values,
                  index=pd.to_datetime(df["TIME_PERIOD"], format="%Y-%m"), dtype=float).sort_index().dropna()
    if s.empty:
        raise ValueError(f"OECD industrial production: no data for {country}")
    _log(f"OECD industrial production {country}", s.index[-1])
    return s


# -------------------------------------------------------------------- FRED

class NoKey(LookupError):
    """FRED_API_KEY isn't set: callers skip the series."""


def fred(series_id: str) -> pd.Series:
    """A FRED series through the official API. Needs FRED_API_KEY (a free key; in GitHub Actions, the repo secret of
    that name). The key is never written to the cache, file names or the provenance ledger."""
    key = os.environ.get("FRED_API_KEY", "").strip()
    name = f"fred_{series_id.lower()}.json"
    if not key and not (DATA_DIR / name).exists():
        raise NoKey(f"FRED_API_KEY not set: skipping {series_id}")
    url = (f"https://api.stlouisfed.org/fred/series/observations?series_id={urllib.parse.quote(series_id)}"
           f"&file_type=json&api_key={urllib.parse.quote(key)}")
    obs = json.loads(_get(url, name))["observations"]
    s = pd.Series({pd.Timestamp(o["date"]): float(o["value"]) for o in obs if o["value"] not in (".", "")}).sort_index()
    _log(f"FRED {series_id}", s.index[-1])
    return s


# ----------------------------------------------------------------- nature

def sunspots_monthly() -> pd.Series:
    raw = _get("https://www.sidc.be/SILSO/INFO/snmtotcsv.php", "silso_monthly.csv")
    rows = [r.split(";") for r in raw.decode().strip().splitlines()]
    idx = pd.to_datetime([f"{int(r[0])}-{int(r[1]):02d}-01" for r in rows])
    s = pd.Series([float(r[3]) for r in rows], index=idx)
    s = s[s >= 0]
    _log("SILSO sunspots", s.index[-1])
    return s


def noaa_table(url: str, name: str) -> pd.Series:
    """Parse a NOAA PSL 'year + 12 months' table into a monthly series."""
    raw = _get(url, name).decode()
    vals, idx = [], []
    for line in raw.splitlines()[1:]:
        parts = line.split()
        if len(parts) != 13 or not parts[0].isdigit():
            continue
        y = int(parts[0])
        for m, v in enumerate(parts[1:], start=1):
            v = float(v)
            if v > -90:
                idx.append(pd.Timestamp(y, m, 1))
                vals.append(v)
    out = pd.Series(vals, index=pd.DatetimeIndex(idx))
    _log(f"NOAA {name.replace('noaa_', '').replace('.txt', '').upper()}", out.index[-1])
    return out
