"""A2: verdicts resting on data more than about a year old are marked."""
import pandas as pd

from cycles import freshness as F

TODAY = pd.Timestamp("2026-12-29")


def test_old_data_marks_only_the_claims_it_supports():
    ds = [{"name": "NOAA AMO", "end": "2023-01-01"}, {"name": "NOAA ONI", "end": "2026-10-01"}]
    claims = [{"id": "a10-amo", "evidence": "x"}, {"id": "a10-enso", "evidence": "y"}]
    old = F.mark("a10", ds, claims, TODAY)
    assert [s["name"] for s in old] == ["NOAA AMO"]
    assert claims[0]["stale_data"][0]["months_old"] > 40 and "Jan 2023" in claims[0]["evidence"]
    assert "stale_data" not in claims[1]


def test_unmapped_stale_data_marks_the_whole_area():
    claims = [{"id": "a2-kitchin"}, {"id": "a2-juglar"}]
    F.mark("a2", [{"name": "OECD industrial production USA", "end": "2023-10-01"}], claims, TODAY)
    assert all("stale_data" in c for c in claims)


def test_historical_series_are_not_stale():
    assert F.stale([{"name": "Our World in Data: deaths-in-wars-project-mars", "end": "2011-12-31"}], TODAY) == []


def test_a_month_of_grace():
    assert F.stale([{"name": "x", "end": "2025-12-01"}], TODAY) == []
    assert F.stale([{"name": "x", "end": "2025-10-01"}], TODAY)
