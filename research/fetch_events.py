"""Event calendars for the volatility calendar (#5), saved as small committed reference files in research/events/.

  fomc.csv          FOMC decision days (last day of each scheduled or unscheduled *meeting*, conference calls left out)
                    from federalreserve.gov (fomchistoricalYYYY.htm to 2020, fomccalendars.htm from 2021), plus
                    intermeeting rate moves announced outside meetings.
  us_cpi.csv        BLS CPI release dates, read from the file names on https://www.bls.gov/bls/news-release/cpi.htm
                    (BLS blocks scripted downloads; the list was read in the built-in browser on 14 Dec 2026).
  rbi_policy.csv    RBI policy announcement days from https://www.rbi.org.in/Scripts/Annualpolicy.aspx (every year page,
                    read in the built-in browser on 14 Dec 2026). Off-cycle announcements flagged.
  india_elections.csv  general-election counting days (results), from the Election Commission timetables.

    .venv/bin/python research/fetch_events.py      (refreshes fomc.csv; the others are fixed lists)
"""
from __future__ import annotations

import re
import urllib.request
from pathlib import Path

import pandas as pd

DIR = Path(__file__).resolve().parent / "events"
UA = {"User-Agent": "Mozilla/5.0"}
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                         "September", "October", "November", "December"], 1)}
INTERMEETING = ["2001-01-03", "2001-04-18", "2001-09-17", "2008-01-22", "2008-10-08", "2020-03-03", "2020-03-15"]


def _month(name: str) -> int | None:
    """'March' -> 3, 'Jan/Feb' -> 2 (a meeting spanning two months ends in the second)."""
    name = name.split("/")[-1].strip()
    for full, i in MONTHS.items():
        if full.startswith(name[:3]):
            return i
    return None


def _get(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return r.read().decode("utf-8", "ignore")


def fomc() -> pd.DataFrame:
    rows = []
    for y in range(1997, 2021):
        html = _get(f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm")
        for h in re.findall(r"<h5[^>]*>([^<]*)</h5>", html):
            m = re.match(r"([\w/]+) (\d+)(?:-(\w+ )?(\d+))?\s+Meeting(?: \(unscheduled\))? - (\d{4})", h.strip())
            if not m:
                continue
            mon, d1, mon2, d2, yy = m.groups()
            month = _month(mon2 or mon)
            rows.append((f"{yy}-{month:02d}-{int(d2 or d1):02d}", "unscheduled" if "unscheduled" in h else "scheduled"))
    cal = _get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm")
    for block in re.split(r'<h4><a id="\d+">', cal)[1:]:
        yy = re.match(r"(\d{4}) FOMC Meetings", block)
        if not yy:
            continue
        for mon, dd in re.findall(r'fomc-meeting__month[^>]*><strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<', block, re.S):
            if _month(mon) is None or "notation" in dd.lower() or "unscheduled" in dd.lower():
                continue
            last = re.findall(r"\d+", dd)[-1]
            first_mon = _month(mon)
            rows.append((f"{yy.group(1)}-{first_mon:02d}-{int(last):02d}", "scheduled"))
    rows += [(d, "intermeeting") for d in INTERMEETING]
    df = pd.DataFrame(rows, columns=["date", "kind"]).drop_duplicates("date").sort_values("date")
    return df


def main() -> None:
    DIR.mkdir(exist_ok=True)
    f = fomc()
    f.to_csv(DIR / "fomc.csv", index=False)
    print("fomc", len(f), f["date"].min(), f["date"].max())


if __name__ == "__main__":
    main()
