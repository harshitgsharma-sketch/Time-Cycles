"""Planet positions and cycle event dates, computed offline with PyEphem (VSOP87 / ELP).

Daily geocentric apparent ecliptic longitudes at 10:00 IST (04:30 UTC, mid Indian session)
for the Sun, Moon, the planets to Pluto, and the mean lunar node (Rahu; Ketu is opposite).
Both tropical (Western) and sidereal (Lahiri, used in Indian astrology) signs are given.

Events found from the daily series (dates are accurate to the day):
  - New and full moons, with eclipses found from shadow geometry (penumbral lunar eclipses included;
    checked against NASA's catalogue in tests/test_ephemeris.py)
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


EARTH_R_KM, AU_KM = 6378.137, 149_597_870.7


def _geometry(t: float):
    """Sun-Moon separation, parallaxes and semi-diameters (radians), geocentric, at ephem date t."""
    m, s = ephem.Moon(t), ephem.Sun(t)
    sep = float(ephem.separation((m.g_ra, m.g_dec), (s.g_ra, s.g_dec)))
    pm = math.asin(EARTH_R_KM / (m.earth_distance * AU_KM))
    ps = math.asin(EARTH_R_KM / (s.earth_distance * AU_KM))
    return sep, pm, ps, float(m.radius), float(s.radius)


def _closest(t: float, metric) -> tuple:
    """Geometry at the minimum of metric(sep) within 4 hours of t (5-minute steps)."""
    best = None
    for k in range(-48, 49):
        g = _geometry(t + k * 5 / 1440)
        if best is None or metric(g[0]) < metric(best[0]):
            best = g
    return best


def solar_eclipse(t: float) -> str:
    """'solar eclipse' if the Moon's disc touches the Sun's anywhere on Earth around new moon t, else ''."""
    sep, pm, ps, sm, ss = _closest(t, lambda x: x)
    return "solar eclipse" if sep < pm - ps + sm + ss else ""


def lunar_eclipse(t: float) -> str:
    """Lunar eclipse type around full moon t ('lunar eclipse (penumbral|partial|total)'), else ''.

    Shadow radii follow Danjon: Earth's radius enlarged by 1/85 for the atmosphere."""
    sep, pm, ps, sm, ss = _closest(t, lambda x: -x)
    gamma = math.pi - sep                      # Moon's distance from the shadow axis
    pm *= 1 + 1 / 85
    pen, umb = pm + ps + ss, pm + ps - ss
    if gamma < umb - sm:
        return "lunar eclipse (total)"
    if gamma < umb + sm:
        return "lunar eclipse (partial)"
    if gamma < pen + sm:
        return "lunar eclipse (penumbral)"
    return ""


def _unwrap(s):
    return np.degrees(np.unwrap(np.radians(s.values)))


def events(df: pd.DataFrame) -> pd.DataFrame:
    ev = []
    idx = df.index

    # Moon phases at their exact moment (dated in IST), with any eclipse at that syzygy.
    for fn, kind, check in ((ephem.next_new_moon, "New moon", solar_eclipse), (ephem.next_full_moon, "Full moon", lunar_eclipse)):
        t = ephem.Date(idx[0].to_pydatetime())
        while True:
            t = fn(t)
            dt = pd.Timestamp(ephem.Date(t).datetime()) + pd.Timedelta(hours=5, minutes=30)
            if dt > idx[-1]:
                break
            ev.append((dt.normalize(), "moon", kind, check(t), f"{dt:%H:%M} IST"))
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
