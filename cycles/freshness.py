"""Mark verdicts that rest on old data.

Every area logs the last date of each dataset it read (sources.LOG -> area["datasets"]). A dataset is *stale* when
its last observation is more than MAX_AGE_DAYS before the run, unless it is historical by design (HISTORICAL).
A stale dataset marks the claims it supports: those listed in USES when the mapping is known, otherwise every
claim in the area (the cautious default). run.py writes the result into each claim ("stale_data") and the area
card, and adds a sentence to the claim's evidence.
"""
from __future__ import annotations

import pandas as pd

MAX_AGE_DAYS = 365 + 30  # "about 12 months", with a month's grace for publication lags

HISTORICAL = {  # series that end by design: old, but not out of date
    "Our World in Data: deaths-in-wars-project-mars": "a historical war-deaths database that ends in 2011",
    "Our World in Data: gdp-maddison-project-database": "an annual research release, normally about two years behind",
    "Our World in Data: population-long-run-with-projections": "includes UN projections",
}

USES = {  # dataset label prefix -> the claims (area-claim ids) that rest on it
    "NOAA AMO": ["a10-a10-amo"],
    "NOAA ONI": ["a10-a10-enso", "a10-a10-enso-farm"],
    "SILSO sunspots": ["a10-a10-solar", "a10-a10-solar-stocks", "a10-a10-jevons"],
    "World Bank commodity prices": ["a7-a7-commodity-short", "a7-a7-supercycle", "a10-a10-enso-farm"],
    "Shiller US home prices": ["a7-a7-property"],
}


def stale(datasets: list[dict], today: pd.Timestamp | None = None) -> list[dict]:
    today = pd.Timestamp.now().normalize() if today is None else today
    out = []
    for d in datasets:
        if d["name"] in HISTORICAL or not d.get("end"):
            continue
        age = (today - pd.Timestamp(d["end"])).days
        if age > MAX_AGE_DAYS:
            out.append({"name": d["name"], "end": d["end"], "months_old": round(age / 30.44)})
    return out


def mark(area_id: str, datasets: list[dict], claims: list[dict], today: pd.Timestamp | None = None) -> list[dict]:
    """Adds "stale_data" to the claims of one area that rest on stale data. Returns the area's stale datasets."""
    old = stale(datasets, today)
    for c in claims:
        key = f"{area_id}-{c['id']}"
        hits = [s for s in old if key in next((v for k, v in USES.items() if s["name"].startswith(k)), [key])]
        if hits:
            c["stale_data"] = hits
            names = "; ".join(f"{s['name']} ends {pd.Timestamp(s['end']):%b %Y}" for s in hits)
            c["evidence"] = f"{c.get('evidence') or ''} Data check: rests on data more than a year old ({names}).".strip()
    return old
