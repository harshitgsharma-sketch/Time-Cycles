"""The monsoon chain: El Nino -> weak monsoon (drought) -> farm output -> rural demand -> stocks (research/FLOW_CYCLES.md).

Each link is tested on the longest data available for it:
  1. El Nino -> drought: June-September ONI (NOAA, 1950-) vs IITM/IMD drought years (rainfall below -10% of normal).
  2. Drought -> farm output: India agriculture value-added growth (World Bank NV.AGR.TOTL.KD.ZG, 1961-; Indian fiscal years).
  3. Drought -> stocks: Sensex (Jul 1997-) from 1 Oct of the monsoon year (when the season's outcome is known) over the
     next 3, 6 and 12 months, and during the season itself (Jun-Sep). Rural-demand sectors (Nifty Auto, FMCG; 2011-)
     relative to the Nifty, described only (two drought years in their history).
Null: drought labels shuffled across years (exact enough with 20,000 draws). Monsoon table: research/monsoon/monsoon_years.csv.

    .venv/bin/python research/monsoon_chain.py      -> research/out/monsoon_chain.json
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

RNG = np.random.default_rng(1871)
OUT = ROOT / "research" / "out" / "monsoon_chain.json"


def monsoon_table(first=1871, last=2026) -> pd.Series:
    t = pd.read_csv(ROOT / "research" / "monsoon" / "monsoon_years.csv")
    cat = pd.Series("normal", index=range(first, last + 1))
    for _, r in t.iterrows():
        cat[int(r["year"])] = r["category"]
    return cat


def perm_p(x: np.ndarray, lab: np.ndarray, side: int, n=20000) -> float:
    real = x[lab].mean() - x[~lab].mean()
    null = np.array([(lambda l: x[l].mean() - x[~l].mean())(RNG.permutation(lab)) for _ in range(n)])
    return float((np.sum(null <= real) + 1) / (n + 1)) if side < 0 else float((np.sum(null >= real) + 1) / (n + 1))


def link_enso(cat: pd.Series) -> dict:
    oni = S.noaa_table("https://psl.noaa.gov/data/correlation/oni.data", "noaa_oni.txt")
    jjas = oni[oni.index.month.isin([6, 7, 8, 9])].groupby(oni.index[oni.index.month.isin([6, 7, 8, 9])].year).mean()
    yrs = [y for y in jjas.index if y in cat.index]
    d = pd.DataFrame({"oni": jjas.loc[yrs], "cat": cat.loc[yrs]})
    nino = d["oni"] >= 0.5
    dr = d["cat"] == "drought"
    from scipy.stats import fisher_exact
    tab = [[int((nino & dr).sum()), int((nino & ~dr).sum())], [int((~nino & dr).sum()), int((~nino & ~dr).sum())]]
    odds, p = fisher_exact(tab, alternative="greater")
    return {"years": f"{min(yrs)}-{max(yrs)}", "el_nino_years": int(nino.sum()), "droughts": int(dr.sum()),
            "drought_share_in_el_nino": round(float(dr[nino].mean()), 2), "drought_share_otherwise": round(float(dr[~nino].mean()), 2),
            "droughts_that_were_el_nino": round(float(nino[dr].mean()), 2), "fisher_p": round(float(p), 4),
            "oni_jjas_2026": round(float(jjas.get(2026, np.nan)), 2) if 2026 in jjas.index else None,
            "drought_list": [int(y) for y in d.index[dr]], "el_nino_list": [int(y) for y in d.index[nino]]}


def link_agri(cat: pd.Series) -> dict:
    g = S.worldbank("NV.AGR.TOTL.KD.ZG", ("IND",))["IND"].dropna()
    yrs = [y for y in g.index if y in cat.index]
    x = g.loc[yrs].values
    dr = (cat.loc[yrs] == "drought").values
    fl = (cat.loc[yrs] == "flood").values
    return {"years": f"{min(yrs)}-{max(yrs)}", "agri_growth_drought_years": round(float(x[dr].mean()), 2),
            "agri_growth_other_years": round(float(x[~dr].mean()), 2), "p_lower": round(perm_p(x, dr, -1), 4),
            "agri_growth_flood_years": round(float(x[fl].mean()), 2) if fl.any() else None,
            "drought_years_with_falling_output": f"{int((x[dr] < 0).sum())}/{int(dr.sum())}",
            "by_drought_year": {int(y): round(float(v), 1) for y, v in zip(np.array(yrs)[dr], x[dr])}}


def link_market(cat: pd.Series) -> dict:
    sx = S.yahoo_daily("^BSESN", start="1997-01-01").dropna()
    nf = S.yahoo_daily("^NSEI", start="2007-01-01").dropna()
    out = {}
    def ret(px, a, b):
        s = px[:a]
        e = px[:b]
        if len(s) == 0 or e.index[-1] <= s.index[-1] or pd.Timestamp(b) > px.index[-1] + pd.Timedelta(days=5):
            return np.nan
        return float(np.log(e.iloc[-1] / s.iloc[-1]))
    rows = []
    for y in range(1997, 2027):
        if pd.Timestamp(y, 6, 1) < sx.index[0]:
            continue
        rows.append({"year": y, "cat": cat.get(y, "normal"),
                     "season_jun_sep": ret(sx, f"{y}-05-31", f"{y}-09-30"),
                     "next_3m": ret(sx, f"{y}-09-30", f"{y}-12-31"),
                     "next_6m": ret(sx, f"{y}-09-30", f"{y + 1}-03-31"),
                     "next_12m": ret(sx, f"{y}-09-30", f"{y + 1}-09-30")})
    d = pd.DataFrame(rows).set_index("year")
    for col in ("season_jun_sep", "next_3m", "next_6m", "next_12m"):
        x = d[col].dropna()
        lab = (d.loc[x.index, "cat"] == "drought").values
        if lab.sum() >= 2:
            out[col] = {"drought_mean_pct": round(float(np.expm1(x.values[lab].mean())) * 100, 1),
                        "other_mean_pct": round(float(np.expm1(x.values[~lab].mean())) * 100, 1),
                        "drought_years": [int(v) for v in x.index[lab]], "p_lower": round(perm_p(x.values, lab, -1), 3),
                        "each_drought_year_pct": {int(k): round(float(np.expm1(v)) * 100, 1) for k, v in x[lab].items()}}
    out["table"] = {int(k): {c: (None if pd.isna(v) else round(float(np.expm1(v)) * 100, 1)) if c != "cat" else v for c, v in r.items()} for k, r in d.iterrows()}
    # Rural-demand sectors vs Nifty (2011-): descriptive
    sect = {}
    for nm, tk in (("Auto", "^CNXAUTO"), ("FMCG", "^CNXFMCG")):
        s = S.yahoo_daily(tk, start="2011-01-01").dropna()
        rel = (s / nf.reindex(s.index).ffill()).dropna()
        sect[nm] = {int(y): round(float(np.expm1(ret(rel, f"{y}-09-30", f"{y + 1}-09-30"))) * 100, 1)
                    for y in range(2011, 2026) if not np.isnan(ret(rel, f"{y}-09-30", f"{y + 1}-09-30"))}
        dr = [y for y in sect[nm] if cat.get(y) == "drought"]
        sect[nm + "_summary"] = {"drought_years": dr, "drought_mean_rel_12m": round(float(np.mean([sect[nm][y] for y in dr])), 1) if dr else None,
                                 "other_mean_rel_12m": round(float(np.mean([v for y, v in sect[nm].items() if y not in dr])), 1)}
    out["rural_sectors_relative_to_nifty_12m_from_oct"] = sect
    return out


def main() -> None:
    cat = monsoon_table()
    res = {"enso_to_drought": link_enso(cat), "drought_to_agri_output": link_agri(cat), "drought_to_stocks": link_market(cat)}
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: (v if k != "drought_to_stocks" else {kk: vv for kk, vv in v.items() if kk != "table"}) for k, v in res.items()}, indent=1)[:6000])


if __name__ == "__main__":
    main()
