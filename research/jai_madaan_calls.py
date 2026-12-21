"""Score Dr. Jai Madaan's dated market calls (TV and podcast appearances, Feb 2025 - Nov 2026).

These are mostly window and sector calls, not bull/bear calls with a horizon, so creator_calls.py's
shuffled-direction null does not fit them. Each claim is checked on its own, as literally as it was said:
index and sector returns over the stated window, and turning points against the stated dates.
Write-up: research/JAI_MADAAN_CALLS.md.

    .venv/bin/python research/jai_madaan_calls.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.sources import yahoo_daily  # noqa: E402

SYM = {
    "NIFTY": "^NSEI", "PHARMA": "^CNXPHARMA", "AUTO": "^CNXAUTO", "BANK": "^NSEBANK",
    "REALTY": "^CNXREALTY", "METAL": "^CNXMETAL", "ENERGY": "^CNXENERGY", "FMCG": "^CNXFMCG",
    "IT": "^CNXIT", "HAL": "HAL.NS", "BEL": "BEL.NS", "GOLD_USD": "GC=F", "SILVER_USD": "SI=F", "USDINR": "INR=X",
}
px = {}
for k, s in SYM.items():
    try:
        px[k] = yahoo_daily(s, start="2023-06-01" if k == "NIFTY" else "2024-06-01").dropna()
    except Exception as e:  # a missing series just drops its checks
        print(f"skip {k}: {e}")

# Gold in rupees per 10 g, scaled so that 16 Oct 2025 matches the MCX record of Rs 1,28,395 (duty and premium).
g_inr = px["GOLD_USD"] / 31.1035 * 10 * px["USDINR"].reindex(px["GOLD_USD"].index).ffill()
g_inr = g_inr * (128_395 / g_inr.loc[:"2025-10-16"].iloc[-1])
px["GOLD_INR"] = g_inr.dropna()


def at(k, d):
    s = px[k]
    return float(s.loc[:d].iloc[-1])


def ret(k, a, b):
    return at(k, b) / at(k, a) - 1


def pct(x):
    return f"{x:+.1%}"


def defence(a, b):
    r = [ret(k, a, b) for k in ("HAL", "BEL") if k in px]
    return sum(r) / len(r) if r else float("nan")


print("=" * 78)
print("A. Malkansview podcast, 7 Feb 2025")
n24, n25 = ret("NIFTY", "2023-12-29", "2024-12-31"), ret("NIFTY", "2024-12-31", "2025-12-31")
print(f"A1 '2025 better than 2024': Nifty 2024 {pct(n24)}, 2025 {pct(n25)}")
print(f"A2 'first half tough, better from April': 7 Feb-31 Mar {pct(ret('NIFTY','2025-02-07','2025-03-31'))}, "
      f"low {px['NIFTY'].loc['2025-02-07':'2025-03-31'].min():.0f}; 1 Apr-31 Dec {pct(ret('NIFTY','2025-03-31','2025-12-31'))}")
a, b = "2025-02-07", "2025-12-31"
print(f"A3 sectors 7 Feb-31 Dec 2025 vs Nifty {pct(ret('NIFTY',a,b))}:")
for k, said in [("BANK", "rises"), ("REALTY", "does well"), ("METAL", "progressive growth"),
                ("PHARMA", "regulation/scrutiny"), ("FMCG", "exporters do well")]:
    print(f"    {k:7s} ({said}): {pct(ret(k,a,b))}")
print(f"    DEFENCE (HAL+BEL avg, 'does well'): {pct(defence(a,b))}")
print(f"A4 'gold & silver beautiful by 2026': 7 Feb 2025 -> 30 Jun 2026 gold(Rs) {pct(ret('GOLD_INR',a,'2026-06-30'))}, "
      f"silver($) {pct(ret('SILVER_USD',a,'2026-06-30'))}, Nifty {pct(ret('NIFTY',a,'2026-06-30'))}")

print("=" * 78)
print("B. CNBC Awaaz Samvat 2082 interview, 24 Oct 2025")
d0 = "2025-10-24"
g0 = at("GOLD_INR", d0)
gmax = px["GOLD_INR"].loc[d0:"2026-03-31"].max()
gmar = px["GOLD_INR"].loc["2026-03-01":"2026-03-31"]
print(f"B1 'gold Rs 1.5-1.6 lakh by March 2026': start ~Rs {g0:,.0f}; max to 31 Mar Rs {gmax:,.0f}; "
      f"March range Rs {gmar.min():,.0f}-{gmar.max():,.0f}; 31 Mar Rs {at('GOLD_INR','2026-03-31'):,.0f}")
for end in ("2026-03-31", "2026-10-23"):
    print(f"B2 sectors 24 Oct 2025 -> {end}, Nifty {pct(ret('NIFTY',d0,end))}:")
    for k, said in [("PHARMA", "medical: better"), ("AUTO", "autos: difficult"), ("METAL", "commodities: better")]:
        print(f"    {k:7s} ({said}): {pct(ret(k,d0,end))}")
    print(f"    DEFENCE (HAL+BEL, 'better'; her own pick): {pct(defence(d0,end))}")
n = px["NIFTY"]
print(f"B3 'no fall this year; volatile till March; jump after 23 Nov then fall; jump in first week of Feb; "
      f"steady rise after March'")
print(f"    24 Oct {at('NIFTY',d0):.0f} | 21 Nov {at('NIFTY','2025-11-21'):.0f} | max 24 Nov-31 Dec "
      f"{n.loc['2025-11-24':'2025-12-31'].max():.0f} on {n.loc['2025-11-24':'2025-12-31'].idxmax().date()} | "
      f"31 Dec {at('NIFTY','2025-12-31'):.0f} | 30 Jan {at('NIFTY','2026-01-30'):.0f} | 6 Feb {at('NIFTY','2026-02-06'):.0f} | "
      f"31 Mar {at('NIFTY','2026-03-31'):.0f}")
print(f"    low 24 Oct-31 Mar {n.loc[d0:'2026-03-31'].min():.0f} on {n.loc[d0:'2026-03-31'].idxmin().date()} "
      f"({pct(n.loc[d0:'2026-03-31'].min()/at('NIFTY',d0)-1)} from 24 Oct)")
print(f"    after March: 31 Mar -> 18 Dec 2026 {pct(ret('NIFTY','2026-03-31','2026-12-18'))}; "
      f"max drawdown in that span {((n.loc['2026-03-31':]/n.loc['2026-03-31':].cummax())-1).min():.1%}")
mon = n.loc["2026-03-01":].resample("ME").last().pct_change().dropna()
print("    monthly after March: " + ", ".join(f"{i:%b} {v:+.1%}" for i, v in mon.items()))

print("=" * 78)
print("F. Zee Business with Anil Singhvi, 18 Nov 2026 (still open)")
print(f"F1 'Nifty will fall by the end of December': 18 Nov {at('NIFTY','2026-11-18'):.0f} -> "
      f"{n.index[-1].date()} {n.iloc[-1]:.0f} ({pct(n.iloc[-1]/at('NIFTY','2026-11-18')-1)})")
