"""C8: one track-record board for every market creator scored in this repo, in the stance/grade CSV format of
Asset-Classes (`knowledge/creator-stances.csv` and `research/creators/grades.csv`, Asset-Classes PR #28), so the
two repositories' ledgers can be merged.

Sources (all already scored elsewhere; nothing is re-scored here):
  Sharad Jhunjhunwala   research/out/sharad_jhunjhunwala_calls_scored.json   (research/CREATOR_CALLS.md)
  David Hickson         research/out/david_hickson_calls_scored.json         (research/HICKSON_CALLS.md)
  Dr. Jai Madaan        the market-call table in research/JAI_MADAAN_CALLS.md, transcribed below
  Four astrologers      research/out/astro_claims.json                       (research/ASTRO_CREATORS.md)

    .venv/bin/python research/creator_board.py
      -> research/creators/stances.csv, research/creators/grades.csv, research/out/creator_board.json,
         dashboard/data/creators.js, dashboard/data/creator-stances.csv
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "out"
CREATORS = ROOT / "research" / "creators"
DASH = ROOT / "dashboard" / "data"
ADDED = "2026-12-30"

# Asset-Classes' columns, in order. Our ids are "TC-0001" (repository-qualified: "time-cycles:TC-0001").
STANCE_COLS = ["ledger_id", "date", "date_precision", "channel", "speaker", "video", "url", "item", "item_kind", "stance",
               "confidence", "horizon_months", "evidence", "source_note", "added"]
GRADE_COLS = ["ledger_id", "channel", "item", "date", "stance", "horizon_months", "due", "status", "excess_pct", "benchmark", "correct"]
# Our index names → Asset-Classes item ids where the board has one; TC_ prefix where it doesn't.
ITEM = {"NIFTY": "NIFTY50", "BANKNIFTY": "SEC_BANK", "SPX": "GLB_SP500", "BANK": "SEC_BANK", "REALTY": "SEC_REALTY",
        "METAL": "SEC_METAL", "PHARMA": "SEC_PHARMA", "AUTO": "SEC_AUTO", "GOLD": "CMD_GOLD", "SILVER": "CMD_SILVER",
        "DEFENCE": "TC_DEFENCE_HAL_BEL"}
MIN_GRADED = 20  # fewer graded calls than this is a log, not a verdict

# Dr. Jai Madaan's 17 market calls (research/JAI_MADAAN_CALLS.md, "Market calls" table). Each was checked on its
# own terms there; the verdict and outcome are copied as written. stance: +1 up / better, -1 down / worse.
JAI = [
    ("2025-02-07", "vCRDXCqBjbc", "NIFTY", +1, 11, "2025 will be better than 2024", "Nifty +10.5% in 2025 vs +8.8% in 2024", "hit"),
    ("2025-02-07", "vCRDXCqBjbc", "NIFTY", +1, 11, "First half tough, better from March-April", "7 Feb-31 Mar -0.2%; 1 Apr-31 Dec +11.1%", "hit"),
    ("2025-02-07", "vCRDXCqBjbc", "BANK", +1, 11, "Banking will rise", "Bank Nifty +18.8% vs Nifty +10.9%", "hit"),
    ("2025-02-07", "vCRDXCqBjbc", "REALTY", +1, 11, "Real estate will do well", "Nifty Realty -4.3%", "miss"),
    ("2025-02-07", "vCRDXCqBjbc", "METAL", +1, 11, "Metals: steady growth", "Nifty Metal +30.1%", "hit"),
    ("2025-02-07", "vCRDXCqBjbc", "DEFENCE", +1, 11, "Defence will do well ('year of Mars')", "HAL+BEL average +29.6%", "hit"),
    ("2025-02-07", "vCRDXCqBjbc", "GOLD", +1, 17, "Gold and silver 'beautiful' long-term into 2026", "To 30 Jun 2026: gold (Rs) +51%, silver ($) +84%", "hit"),
    ("2025-10-24", "O3T0y-Hx1jg", "GOLD", +1, 5, "Gold at Rs 1.5-1.6 lakh per 10 g by March 2026", "March range ~Rs 1.39-1.64L, 31 Mar ~Rs 1.49L", "hit"),
    ("2025-10-24", "O3T0y-Hx1jg", "PHARMA", +1, 5, "Medical sector does better (to March)", "Pharma -0.6% vs Nifty -13.4%", "hit"),
    ("2025-10-24", "O3T0y-Hx1jg", "METAL", +1, 5, "Commodities do better", "Metal +7.6% vs Nifty -13.4%", "hit"),
    ("2025-10-24", "O3T0y-Hx1jg", "AUTO", -1, 5, "Autos will struggle", "Auto -12.3% vs Nifty -13.4% (to March)", "miss"),
    ("2025-10-24", "O3T0y-Hx1jg", "DEFENCE", +1, 5, "Defence is where I'd personally put my money", "HAL+BEL -16.3% vs Nifty -13.4% (to March)", "miss"),
    ("2025-10-24", "O3T0y-Hx1jg", "NIFTY", +1, 12, "I don't see a fall in equities this year", "Nifty fell 13.4% to 30 Mar 2026; Samvat year -12.4%", "miss"),
    ("2025-10-24", "O3T0y-Hx1jg", "NIFTY", +1, 1, "A jump after 23 November, then a fall", "Peak 27 Nov (+0.6% from 21 Nov), then down", "hit"),
    ("2025-10-24", "O3T0y-Hx1jg", "NIFTY", +1, 4, "The next jump in the first week of February", "30 Jan -> 6 Feb +1.5%", "hit"),
    ("2025-10-24", "O3T0y-Hx1jg", "NIFTY", +1, 9, "After March, 'constantly growing'", "31 Mar -> 18 Dec 2026 +15.2%, with a 10% drawdown", "partial"),
    ("2026-11-18", "hm32UxQF9ew", "NIFTY", -1, 1, "Nifty will fall by the end of December", "18 Nov -> 18 Dec +2.0% (open)", "open"),
]
ASTRO_STANCE = {"Prashant Kapoor (AstroKapoor)": +1, "Prof. Krish Murali Eswar (KP astrology, Astro Learn)": -1,
                "Naresh Kumar (Astro Naresh)": -1, "Kaalabiravaa Financial Astrology": +1}
ASTRO_HORIZON = {"Prashant Kapoor (AstroKapoor)": 6, "Prof. Krish Murali Eswar (KP astrology, Astro Learn)": 8,
                 "Naresh Kumar (Astro Naresh)": 1, "Kaalabiravaa Financial Astrology": 1}


def _due(d: str, months: float) -> str:
    return (pd.Timestamp(d) + pd.DateOffset(months=max(1, round(months)))).strftime("%Y-%m")


def scored(path: str, channel: str, write_up: str, rows: list, grades: list) -> dict:
    d = json.loads((OUT / path).read_text())
    for c in sorted(d["calls"], key=lambda c: c["date"]):
        lid = f"TC-{len(rows) + 1:04d}"
        stance = 1 if c["call"] == "bull" else -1
        months = round(c["stated_h"] / 21)
        rows.append({"ledger_id": lid, "date": c["date"], "date_precision": "day", "channel": channel, "speaker": "",
                     "video": c["video_id"], "url": f"https://www.youtube.com/watch?v={c['video_id']}", "item": ITEM.get(c["index"], c["index"]),
                     "item_kind": "index", "stance": stance, "confidence": "stated", "horizon_months": months,
                     "evidence": c["evidence"], "source_note": write_up, "added": ADDED})
        r = c.get("ret_stated")
        grades.append({"ledger_id": lid, "channel": channel, "item": ITEM.get(c["index"], c["index"]), "date": c["date"], "stance": stance,
                       "horizon_months": months, "due": _due(c["date"], c["stated_h"] / 21),
                       "status": "graded" if r is not None else "pending",
                       "excess_pct": "" if r is None else round(100 * r, 2), "benchmark": "index return over the stated horizon",
                       "correct": "" if r is None else int((r > 0) == (stance > 0))})
    h = d["horizons"]["stated"]
    return {"channel": channel, "write_up": write_up, "calls": d["n_calls"], "graded": h["n"], "hits": h["hits"], "hit_rate": h["hit_rate"],
            "baseline": h["always_long_rate"], "baseline_label": "always long, same dates", "p": h.get("p_shuffle"),
            "follow_pct": 100 * h["signed_mean"], "long_pct": 100 * h["long_mean"], "method": "bull/bear calls at the creator's own horizon"}


def main() -> None:
    rows, grades, board = [], [], []
    board.append(scored("sharad_jhunjhunwala_calls_scored.json", "Sharad Jhunjhunwala (@sharadjhun)", "research/CREATOR_CALLS.md", rows, grades))
    board.append(scored("david_hickson_calls_scored.json", "David Hickson (Hurst cycles)", "research/HICKSON_CALLS.md", rows, grades))

    hits = misses = 0
    for d, vid, item, stance, months, claim, outcome, verdict in JAI:
        lid = f"TC-{len(rows) + 1:04d}"
        rows.append({"ledger_id": lid, "date": d, "date_precision": "day", "channel": "Dr. Jai Madaan (TV and podcast guest)", "speaker": "Jai Madaan",
                     "video": vid, "url": f"https://www.youtube.com/watch?v={vid}", "item": ITEM[item], "item_kind": "index", "stance": stance,
                     "confidence": "stated", "horizon_months": months, "evidence": claim, "source_note": "research/JAI_MADAAN_CALLS.md", "added": ADDED})
        grades.append({"ledger_id": lid, "channel": "Dr. Jai Madaan (TV and podcast guest)", "item": ITEM[item], "date": d, "stance": stance,
                       "horizon_months": months, "due": _due(d, months), "status": "graded" if verdict in ("hit", "miss") else verdict,
                       "excess_pct": "", "benchmark": outcome, "correct": {"hit": 1, "miss": 0}.get(verdict, "")})
        hits += verdict == "hit"; misses += verdict == "miss"
    board.append({"channel": "Dr. Jai Madaan (TV and podcast guest)", "write_up": "research/JAI_MADAAN_CALLS.md", "calls": len(JAI),
                  "graded": hits + misses, "hits": hits, "hit_rate": hits / (hits + misses), "baseline": None,
                  "baseline_label": "none: window and sector calls, each checked on its own terms", "p": None,
                  "method": "window and sector calls checked one by one; the biggest call ('no fall this year') missed by -13%"})

    astro = json.loads((OUT / "astro_claims.json").read_text())["calls"]
    for c in astro:
        lid = f"TC-{len(rows) + 1:04d}"
        made = c["made"] if len(c["made"]) == 10 else c["made"] + "-15"
        prec = "day" if len(c["made"]) == 10 else "month"
        v = c["verdict"].lower()
        status = "graded" if v.startswith("wrong:") or v.startswith("right") else "pending"
        stance = ASTRO_STANCE[c["who"]]
        rows.append({"ledger_id": lid, "date": made, "date_precision": prec, "channel": c["who"], "speaker": "", "video": "", "url": "",
                     "item": "NIFTY50", "item_kind": "index", "stance": stance, "confidence": "stated", "horizon_months": ASTRO_HORIZON[c["who"]],
                     "evidence": c["claim"], "source_note": "research/ASTRO_CREATORS.md", "added": ADDED})
        m = re.search(r"([+-]\d+(?:\.\d+)?)%", c.get("latest_in_window", ""))
        grades.append({"ledger_id": lid, "channel": c["who"], "item": "NIFTY50", "date": made, "stance": stance, "horizon_months": ASTRO_HORIZON[c["who"]],
                       "due": _due(made, ASTRO_HORIZON[c["who"]]), "status": status if status == "graded" else "pending: " + c["verdict"],
                       "excess_pct": m.group(1) if m else "", "benchmark": "Nifty move from the call's start", "correct": 0 if status == "graded" else ""})
    wrong = sum(1 for c in astro if c["verdict"].lower().startswith("wrong:"))  # "wrong so far" stays pending
    board.append({"channel": "Four financial astrologers", "write_up": "research/ASTRO_CREATORS.md", "calls": len(astro), "graded": wrong, "hits": 0,
                  "hit_rate": 0.0, "baseline": None, "baseline_label": "none: dated turning-point calls", "p": None,
                  "method": "dated turning-point and crash calls; " + "; ".join(f"{c['who'].split(' (')[0]}: {c['verdict']}" for c in astro)})

    for b in board:
        if b["graded"] < MIN_GRADED:
            b["verdict"] = "Too few calls to judge"
        elif b["p"] is not None and b["p"] < 0.05 and b["hit_rate"] > (b["baseline"] or 0):
            b["verdict"] = "Skill shown"
        else:
            b["verdict"] = "No skill shown"

    CREATORS.mkdir(parents=True, exist_ok=True)
    for name, cols, data in (("stances.csv", STANCE_COLS, rows), ("grades.csv", GRADE_COLS, grades)):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
        w.writeheader(); w.writerows(data)
        (CREATORS / name).write_text(buf.getvalue())
        if name == "stances.csv":
            (DASH / "creator-stances.csv").write_text(buf.getvalue())
    summary = {"generated": str(date.today()), "min_graded": MIN_GRADED, "board": board,
               "calls": [{**r, **{k: g[k] for k in ("due", "status", "excess_pct", "benchmark", "correct")}} for r, g in zip(rows, grades)]}
    (OUT / "creator_board.json").write_text(json.dumps(summary, indent=1))
    (DASH / "creators.js").write_text("window.CREATORS = " + json.dumps(summary, separators=(",", ":")) + ";\n")
    for b in board:
        print(f"{b['channel'][:44]:<44} calls {b['calls']:>4}  graded {b['graded']:>4}  hit {b['hit_rate']:.0%}  "
              f"baseline {'' if b['baseline'] is None else format(b['baseline'], '.0%'):>4}  {b['verdict']}")


if __name__ == "__main__":
    main()
