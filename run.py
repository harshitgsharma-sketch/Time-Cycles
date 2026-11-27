"""Refresh data, run every area's analysis and write the dashboard data files.

Usage:
  .venv/bin/python run.py                 # all ten areas (cached data where fresh)
  .venv/bin/python run.py --refresh       # force fresh downloads
  .venv/bin/python run.py --only a2,a7    # just some areas (hub keeps the others' last results)
"""
import importlib
import json
import math
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from cycles import page, sources
from cycles.analysis import analyze
from cycles.data import MARKETS, fetch_daily

ROOT = Path(__file__).resolve().parent
AREAS = ["a1_lab", "a2_economic", "a3_credit", "a4_monetary", None, "a6_sentiment",
         "a7_sectors", "a8_demography", "a9_geopolitics", "a10_nature"]  # None = area 5 (market)


def _clean(o):
    if isinstance(o, float):
        return None if not math.isfinite(o) else round(o, 6)
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_clean(v) for v in o]
    return o


def run_market(refresh):
    out = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "markets": {}}
    for key, m in MARKETS.items():
        start = "2000-01-01"
        close = fetch_daily(m["symbol"], start=start, refresh=refresh)
        out["markets"][key] = analyze(close, m["name"])
    (ROOT / "dashboard" / "data.js").write_text("window.CYCLE_DATA = " + json.dumps(_clean(out), separators=(",", ":")) + ";\n")
    parts, any_sig, beats = [], False, False
    for res in out["markets"].values():
        sig = [p for p in res["peaks"] if p["significant"]]
        any_sig |= bool(sig)
        bt = res["backtest"]
        beats |= bool(bt and bt["p_value"] < 0.05)
        loose = [p for p in res["peaks"] if p.get("beats_band") and not p["significant"]]
        txt = (", ".join(f"{p['period']:.0f}-week" for p in sig) + " cycle clears the strict bar" if sig else
               ("no cycle clears the strict bar (" + ", ".join(f"{p['period']:.0f}w" for p in loose) + " beat the loose band only)" if loose
                else "no cycle beats noise"))
        parts.append(f"{res['name']}: {txt}" + (f", out-of-sample p = {bt['p_value']:.2f}" if bt else ""))
    cal = calendar_summary()
    status = ("supported" if beats or cal["status"] == "supported"
              else "mixed" if any_sig or cal["status"] == "mixed" else "not supported")
    return {"id": "a5", "num": 5, "title": "Market price-and-time cycles",
            "question": "Do stock indices bottom on regular Hurst-style cycles, or follow the calendar?", "status": status,
            "headline": "; ".join(parts) + ". " + cal["text"],
            "href": "market.html"}


def calendar_summary():
    """Run the calendar tests page (presidential cycle, seasonality) and summarise it for the hub."""
    area = importlib.import_module("areas.a5_calendar").build()
    page.write_area(area)
    return {"status": area["status"], "text": area["headline"]}


def main():
    refresh = "--refresh" in sys.argv
    sources.REFRESH = refresh
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))

    hub_file = page.OUT_DIR / "hub.js"
    previous = {}
    if hub_file.exists():
        try:
            previous = {a["id"]: a for a in json.loads(hub_file.read_text()[len("window.HUB = "):-2])["areas"]}
        except Exception:
            previous = {}

    cards = []
    for i, mod in enumerate(AREAS, start=1):
        aid = f"a{i}"
        if only and aid not in only:
            if aid in previous:
                cards.append(previous[aid])
            continue
        t0 = time.time()
        try:
            if mod is None:
                card = run_market(refresh)
            else:
                area = importlib.import_module(f"areas.{mod}").build()
                page.write_area(area)
                card = {k: area[k] for k in ("id", "num", "title", "question", "status", "headline")}
                card["href"] = f"area.html?id={aid}"
            print(f"[{aid:>3}] {card['status']:<14} {time.time() - t0:5.1f}s  {card['title']}")
        except Exception as e:
            traceback.print_exc()
            card = previous.get(aid) or {"id": aid, "num": i, "title": f"Area {i}", "question": "", "href": f"area.html?id={aid}"}
            card = dict(card, status="error", headline=f"Last run failed: {type(e).__name__}: {e}")
            print(f"[{aid:>3}] ERROR {e}")
        cards.append(card)

    page.write_hub(sorted(cards, key=lambda c: c["num"]), datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    print("wrote dashboard/data/ — open http://localhost:8777 after: python3 -m http.server 8777 --directory dashboard")


if __name__ == "__main__":
    main()
