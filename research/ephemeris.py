"""Planet positions and cycle event dates, computed offline with PyEphem (VSOP87 / ELP).

Daily geocentric apparent ecliptic longitudes at 10:00 IST (04:30 UTC, mid Indian session)
for the Sun, Moon, the planets to Pluto, and the mean lunar node (Rahu; Ketu is opposite).
Both tropical (Western) and sidereal (Lahiri, used in Indian astrology) signs are given.

Events found from the daily series (dates are accurate to the day):
  - New and full moons, with an approximate eclipse flag (Moon close to the ecliptic at syzygy)
  - Retrograde and direct stations of Mercury, Venus, Mars, Jupiter, Saturn
  - Sign changes (sidereal and tropical) of the Sun, Mars, Jupiter, Saturn, Rahu
  - Conjunctions, squares, trines and oppositions between Sun, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto

Usage: .venv/bin/python research/ephemeris.py [start] [end]   (default 1990-01-01 2032-12-31)
Writes data/ephemeris_daily.csv and research/out/planet_events.csv.
"""
import math
import sys
from pathlib import Path

import ephem
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BODIES = {"sun": ephem.Sun, "moon": ephem.Moon, "mercury": ephem.Mercury, "venus": ephem.Venus, "mars": ephem.Mars,
          "jupiter": ephem.Jupiter, "saturn": ephem.Saturn, "uranus": ephem.Uranus, "neptune": ephem.Neptune, "pluto": ephem.Pluto}
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
RASHI = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena"]
ASPECTS = {0: "conjunction", 90: "square", 120: "trine", 180: "opposition"}
ASPECT_BODIES = ["sun", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]


def lahiri(dt: pd.Timestamp) -> float:
    """Lahiri ayanamsa in degrees (linear fit, good to about 1 arc-minute over 1900–2100)."""
    t = (dt - pd.Timestamp("2000-01-01")).days / 365.25
    return 23.853 + 0.0139694 * t + 3.1e-8 * t * t


def mean_node(dt: pd.Timestamp) -> float:
    """Mean longitude of the Moon's ascending node (Rahu), degrees, tropical (Meeus 47.7)."""
    T = ((dt - pd.Timestamp("2000-01-01 12:00")).total_seconds() / 86400) / 36525
    return (125.0445479 - 1934.1362891 * T + 0.0020754 * T * T) % 360


def daily(start="1990-01-01", end="2032-12-31") -> pd.DataFrame:
    days = pd.date_range(start, end, freq="D")
    rows = []
    for d in days:
        t = d + pd.Timedelta(hours=4, minutes=30)
        when = ephem.Date(t.to_pydatetime())
        row = {"date": d}
        for name, cls in BODIES.items():
            b = cls(when)
            ec = ephem.Ecliptic(b, epoch=when)
            row[name] = math.degrees(ec.lon) % 360
            if name == "moon":
                row["moon_lat"] = math.degrees(ec.lat)
        row["rahu"] = mean_node(t)
        row["ayanamsa"] = lahiri(t)
        rows.append(row)
    df = pd.DataFrame(rows).set_index("date")
    df["elongation"] = (df["moon"] - df["sun"]) % 360          # 0 = new moon, 180 = full moon
    df["moon_age"] = df["elongation"] / 360 * 29.530589        # days since new moon (approx)
    return df


def _unwrap(s):
    return np.degrees(np.unwrap(np.radians(s.values)))


def events(df: pd.DataFrame) -> pd.DataFrame:
    ev = []
    idx = df.index

    # Moon phases at their exact moment (dated in IST). Eclipse flag from the Moon's ecliptic
    # latitude at that moment: solar if |lat| < 1.45°, lunar (umbral or deep penumbral) if |lat| < 0.95°.
    for fn, kind, lim, lab in ((ephem.next_new_moon, "New moon", 1.45, "solar eclipse (approx)"),
                               (ephem.next_full_moon, "Full moon", 0.95, "lunar eclipse (approx)")):
        t = ephem.Date(idx[0].to_pydatetime())
        while True:
            t = fn(t)
            dt = pd.Timestamp(ephem.Date(t).datetime()) + pd.Timedelta(hours=5, minutes=30)
            if dt > idx[-1]:
                break
            lat = math.degrees(ephem.Ecliptic(ephem.Moon(t), epoch=t).lat)
            ev.append((dt.normalize(), "moon", kind, lab if abs(lat) < lim else "", f"{dt:%H:%M} IST"))
            t = ephem.Date(t + 1)

    # Stations: daily motion changes sign.
    for p in ["mercury", "venus", "mars", "jupiter", "saturn"]:
        u = _unwrap(df[p])
        v = np.diff(u)
        for i in np.where(np.sign(v[1:]) != np.sign(v[:-1]))[0]:
            kind = "Retrograde station" if v[i + 1] < 0 else "Direct station"
            ev.append((idx[i + 1], p, kind, "", f"{df[p].iloc[i + 1]:.1f}°"))

    # Sign changes.
    for p in ["sun", "mars", "jupiter", "saturn", "rahu"]:
        trop = (df[p] // 30).astype(int)
        sid = (((df[p] - df["ayanamsa"]) % 360) // 30).astype(int)
        for lab, s, names in (("tropical", trop, SIGNS), ("sidereal", sid, RASHI)):
            ch = np.where(s.values[1:] != s.values[:-1])[0] + 1
            for i in ch:
                ev.append((idx[i], p, f"Enters {names[s.values[i]]}", lab, ""))

    # Aspects between slower bodies.
    for a_i, a in enumerate(ASPECT_BODIES):
        for b in ASPECT_BODIES[a_i + 1:]:
            sep = (df[a] - df[b]) % 360
            for ang, nm in ASPECTS.items():
                targets = {ang, (360 - ang) % 360}
                for t in targets:
                    d = ((sep - t + 180) % 360) - 180
                    s = np.sign(d.values)
                    for i in np.where((s[1:] != s[:-1]) & (np.abs(d.values[1:]) < 5))[0]:
                        j = i if abs(d.values[i]) < abs(d.values[i + 1]) else i + 1
                        ev.append((idx[j], f"{a}-{b}", nm.capitalize(), "", ""))
    out = pd.DataFrame(ev, columns=["date", "body", "event", "detail", "position"]).drop_duplicates(["date", "body", "event", "detail"])
    return out.sort_values(["date", "body"]).reset_index(drop=True)


if __name__ == "__main__":
    start, end = (sys.argv[1:3] + ["1990-01-01", "2032-12-31"][len(sys.argv[1:3]):])
    df = daily(start, end)
    (ROOT / "data").mkdir(exist_ok=True)
    df.round(4).to_csv(ROOT / "data" / "ephemeris_daily.csv")
    ev = events(df)
    (ROOT / "research" / "out").mkdir(parents=True, exist_ok=True)
    ev.to_csv(ROOT / "research" / "out" / "planet_events.csv", index=False)
    print(f"{len(df)} days, {len(ev)} events")
    print(ev["event"].value_counts().head(20).to_string())
