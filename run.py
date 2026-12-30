"""Refresh data, run every area's analysis and write the dashboard data files.

Usage:
  .venv/bin/python run.py                 # all ten areas (cached data where fresh)
  .venv/bin/python run.py --refresh       # force fresh downloads
  .venv/bin/python run.py --only a2,a7    # just some areas (the site index keeps the others' last results)
"""
import importlib
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from cycles import freshness, page, provenance, sources
from cycles.history import HISTORY
from areas import lab_page, research

AREAS = ["a1_lab", "a2_economic", "a3_credit", "a4_monetary", "a5_market", "a6_sentiment",
         "a7_sectors", "a8_demography", "a9_geopolitics", "a10_nature"]
CARD_KEYS = ("id", "num", "title", "question", "status", "headline", "takeaway", "evidence", "stale_data")


def _load_previous():
    f = page.OUT_DIR / "hub.js"
    if not f.exists():
        return {}
    try:
        data = json.loads(f.read_text()[len("window.HUB = "):-2])
    except Exception:
        return {}
    prev = {a["id"]: {"card": a} for a in data.get("areas", [])}
    for c in data.get("claims", []):
        prev.setdefault(c["area"], {}).setdefault("claims", []).append(c)
    for n in data.get("now", []):
        prev.setdefault(n["area"], {}).setdefault("now", []).append(n)
    return prev


FADE_NOTE = {"fading": "Fade check: getting weaker over time (significant).",
             "weaker": "Fade check: weaker in recent years, though not significantly.",
             "steady": "Fade check: no sign of fading.",
             "too few years": "Fade check: too few years to tell."}


def _fade_check(claims):
    """T8: every claim that holds up gets a fade check (research/fade_check.py) or a stated exemption."""
    sys.path.insert(0, str(Path(__file__).resolve().parent / "research"))
    try:
        import fade_check
        res = fade_check.run()
        fade_check.lab.save("fade_check", res)
    except Exception as e:
        print(f"fade check failed: {type(e).__name__}: {e}")
        return
    for c in claims:
        if c.get("verdict") != "supported":
            continue
        key = f"{c['area']}-{c['id']}"
        r = res["claims"].get(key)
        if r:
            c["fade"] = r["verdict"]
            c["evidence"] = f"{c.get('evidence') or ''} {FADE_NOTE[r['verdict']]}".strip()
        else:
            c["fade"] = "exempt"
            c["evidence"] = f"{c.get('evidence') or ''} Fade check: not applied. {res['exempt'].get(key, 'No fade probe yet.')}".strip()


def _replication(claims):
    """#11: add a "replicates elsewhere?" line to each claim re-run in 15 more markets (research/out/replication.json)."""
    f = page.OUT_DIR.parents[1] / "research" / "out" / "replication.json"
    if not f.exists():
        return
    rep = {s["site_claim"]: s for s in json.loads(f.read_text())["claims"].values()}
    for c in claims:
        s = rep.get(c["id"])
        if not s:
            continue
        c["replication"] = s["verdict"]
        n = s["markets"]
        how = (f"{s['same_direction']} of {n} other markets in the same direction" if "same_direction" in s
               else f"{s['count']} of {n} other markets pass")
        c["evidence"] = f"{c.get('evidence') or ''} Elsewhere: {s['verdict']} ({how}; research/REPLICATION.md).".strip()


def _write_guide(generated):
    """B6: the numbers the Indian-investor guide and its calculator quote, from the pre-registered survivor study (#4)."""
    f = page.OUT_DIR.parents[1] / "research" / "out" / "survivor_stack.json"
    if not f.exists():
        return
    n = json.loads(f.read_text())["nifty"]
    keep = ("cagr", "vol", "max_dd", "terminal_x", "turnover_per_year", "time_in_market", "cost_per_year")
    data = {"generated": generated, "market": n.get("market", "Nifty 50"), "from": n["from"], "to": n["to"],
            "strategies": {k: {m: v[m] for m in keep if m in v} for k, v in n["strategies"].items()},
            "tax": n["H4_4_tax"]}
    (page.OUT_DIR / "guide.js").write_text("window.GUIDE = " + json.dumps(data, separators=(",", ":")) + ";\n")


def main():
    refresh = "--refresh" in sys.argv
    sources.REFRESH = refresh
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    previous = _load_previous()
    try:  # areas skipped with --only keep their last recorded inputs
        inputs = {a: {f["file"]: f["sha256"] for f in fs} for a, fs in json.loads(provenance.LAST_RUN.read_text())["areas"].items()}
    except (OSError, ValueError, KeyError):
        inputs = {}

    cards, claims, now = [], [], []
    for i, mod in enumerate(AREAS, start=1):
        aid = f"a{i}"
        href = f"area.html?id={aid}"
        if only and aid not in only:
            prev = previous.get(aid, {})
            if "card" in prev:
                cards.append(prev["card"])
            claims += prev.get("claims", [])
            now += prev.get("now", [])
            continue
        t0 = time.time()
        sources.LOG.clear()
        provenance.USED.clear()
        try:
            area = importlib.import_module(f"areas.{mod}").build()
            area = research.extend(area)  # findings from research/ (creators, flows, astrology, positioning)
            area["datasets"] = [{"name": k, "end": v} for k, v in sorted(sources.LOG.items(), key=lambda kv: kv[1])]
            area["stale_data"] = freshness.mark(aid, area["datasets"], area.get("claims", []))
            page.write_area(area)
            inputs[aid] = dict(provenance.USED)
            card = {k: area.get(k) for k in CARD_KEYS}
            card["href"] = href
            card["datasets"] = area["datasets"]
            for c in area.get("claims", []):
                c.update(area=aid, area_title=area["title"], href=c.get("href") or href + ("#" + page.slug(c["panel"]) if c.get("panel") else ""))
                claims.append(c)
            for n in area.get("now", []):
                n.update(area=aid, area_title=area["title"], href=href)
                now.append(n)
            print(f"[{aid:>3}] {card['status']:<14} {time.time() - t0:5.1f}s  {len(area.get('claims', [])):>2} claims  {card['title']}")
        except Exception as e:
            traceback.print_exc()
            prev = previous.get(aid, {})
            card = dict(prev.get("card") or {"id": aid, "num": i, "title": f"Area {i}", "question": "", "href": href},
                        status="error", headline=f"Last run failed: {type(e).__name__}: {e}")
            claims += prev.get("claims", [])
            now += prev.get("now", [])
            print(f"[{aid:>3}] ERROR {e}")
        cards.append(card)

    _fade_check(claims)
    _replication(claims)

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    page.write_hub(sorted(cards, key=lambda c: c["num"]), generated, claims, now, HISTORY)
    _write_guide(generated)
    provenance.write_last_run(inputs, generated)  # which cached files (by SHA-256) each area's verdicts came from
    lab_page.write()  # New tests page, upcoming events
    print(f"{len(claims)} claims, {len(now)} current readings → dashboard/data/hub.js")
    print("open http://localhost:8777 after: python3 -m http.server 8777 --directory dashboard")


if __name__ == "__main__":
    main()
