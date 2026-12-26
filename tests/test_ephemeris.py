"""Eclipse detection in research/ephemeris.py against NASA's eclipse catalogue (Espenak & Meeus), 2016-2030."""
import sys
from pathlib import Path

import ephem
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import ephemeris as E  # noqa: E402

REF = pd.read_csv(Path(__file__).parent / "data" / "nasa_eclipses_2016_2030.csv", parse_dates=["date_utc"])
# NASA's faintest penumbral eclipse in the window (magnitude 0.017); Danjon's shadow puts it 0.005 short of contact.
BORDERLINE = {pd.Timestamp("2016-08-18")}


def _found():
    out = []
    for fn, check, kind in ((ephem.next_new_moon, E.solar_eclipse, "solar"), (ephem.next_full_moon, E.lunar_eclipse, "lunar")):
        t = ephem.Date("2016-01-01")
        while True:
            t = fn(t)
            if t > ephem.Date("2031-01-01"):
                break
            label = check(t)
            if label:
                typ = label.split("(")[-1].rstrip(")") if kind == "lunar" else ""
                out.append((pd.Timestamp(ephem.Date(t).datetime()).normalize(), kind, typ))
            t = ephem.Date(t + 1)
    return out


FOUND = _found()


def _match(day, kind, rows):
    return [r for r in rows if r[1] == kind and abs((r[0] - day).days) <= 1]


def test_every_nasa_eclipse_found():
    missing = [(d.date(), k) for d, k in zip(REF["date_utc"], REF["kind"])
               if d not in BORDERLINE and not _match(d, k, FOUND)]
    assert missing == []


def test_no_eclipse_that_nasa_lacks():
    ref = list(zip(REF["date_utc"], REF["kind"], REF["type"]))
    extra = [(d.date(), k) for d, k, _ in FOUND if not _match(d, k, ref)]
    assert extra == []


def test_lunar_types_match():
    wrong = []
    for d, k, typ in zip(REF["date_utc"], REF["kind"], REF["type"]):
        if k == "lunar" and d not in BORDERLINE:
            got = _match(d, k, FOUND)[0][2]
            if got != typ:
                wrong.append((d.date(), typ, got))
    assert wrong == []
