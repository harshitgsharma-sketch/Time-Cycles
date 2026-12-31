"""Fill the working paper's tables and in-text numbers from the repository's results, so no number is typed by hand.

Every block between <!-- BEGIN:name --> and <!-- END:name --> in paper/working-paper.md is regenerated.
tests/test_paper.py fails if the paper is out of date with the results.

    .venv/bin/python paper/build.py          # rewrite the blocks
    .venv/bin/python paper/build.py --check  # exit 1 if anything would change
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "out"
PAPER = ROOT / "paper" / "working-paper.md"


def _js(path: Path, prefix: str) -> dict:
    t = path.read_text().strip()
    return json.loads(t[len(prefix):].rstrip(";"))


def blocks() -> dict[str, str]:
    hub = _js(ROOT / "dashboard/data/hub.js", "window.HUB = ")
    rep = json.loads((OUT / "replication.json").read_text())
    fade = json.loads((OUT / "fade_check.json").read_text())
    surv = json.loads((OUT / "survivor_stack.json").read_text())["nifty"]
    court = json.loads((OUT / "cycle_court.json").read_text())
    life = json.loads((OUT / "effect_lifecycle.json").read_text())["H3_1_pooled"]
    board = json.loads((OUT / "creator_board.json").read_text())["board"]
    ledger = [json.loads(x) for x in (ROOT / "research/ledger/predictions.jsonl").read_text().splitlines() if x.strip()]

    v = Counter(c["verdict"] for c in hub["claims"])
    b = {}
    b["tally"] = (f"{len(hub['claims'])} claims: {v['supported']} hold up, {v['mixed']} partly hold, {v['not supported']} do not, "
                  f"and {v['descriptive']} cannot be tested (too few repeats).")

    rows = ["| Area | Verdict | Claims | Hold up | Partly | Do not | Untestable |", "|---|---|---|---|---|---|---|"]
    for a in hub["areas"]:
        cs = [c for c in hub["claims"] if c["area"] == a["id"]]
        cv = Counter(c["verdict"] for c in cs)
        rows.append(f"| {a['num']}. {a['title']} | {a['status']} | {len(cs)} | {cv['supported']} | {cv['mixed']} | {cv['not supported']} | {cv['descriptive']} |")
    b["areas"] = "\n".join(rows)

    sup = [c for c in hub["claims"] if c["verdict"] == "supported"]
    b["supported"] = "\n".join(["| Claim | Market | Evidence |", "|---|---|---|"] +
                               [f"| {c['claim']} | {c['market']} | {c['evidence'].split(' Fade check')[0].split(' Elsewhere:')[0].split(' (research/')[0]} |" for c in sup])

    cal = court["H10_1_calibration"]
    pw = court["H10_2_power"]
    b["court"] = (f"On 500 random day sets the court passed {cal['random days']['holds_up_rate']:.1%} as holding up, and on 500 random spans "
                  f"{cal['random spans']['holds_up_rate']:.1%}. A planted +10 bp/day on a quarter of days was found {pw['scattered']['holds_up_rate']:.1%} "
                  f"of the time when scattered and {pw['clustered']['holds_up_rate']:.1%} when clustered. Random day-of-month rules passed "
                  f"{cal['random days-of-month']['holds_up_rate']:.1%}, falling to {cal['random days-of-month, link broken']['holds_up_rate']:.1%} once the "
                  f"calendar link was broken.")

    rows = ["| Claim | Verdict | Markets in the claimed direction | Pooled effect (se) | Claim p, Holm |", "|---|---|---|---|---|"]
    for cid, s in rep["claims"].items():
        same = f"{s['same_direction']} of {s['markets']}" if "same_direction" in s else f"{s['count']} of {s['markets']} pass"
        pool = f"{s['pooled']['effect']:+.2f} ({s['pooled']['se']:.2f})" if "pooled" in s else "–"
        rows.append(f"| {cid} {s['label']} | {s['verdict']} | {same} | {pool} | {s['p_claim_holm']:.3g} |")
    b["replication"] = "\n".join(rows)

    rows = ["| Claim | Measure | Early half | Late half | Trend p (one-sided) | Verdict |", "|---|---|---|---|---|---|"]
    for k, c in fade["claims"].items():
        rows.append(f"| {k} | {c['measure']} | {c['early_half']:+.3g} | {c['late_half']:+.3g} | {c['p_fade_one_sided']:.3f} | {c['verdict']} |")
    b["fade"] = "\n".join(rows) + (f"\n\nAcross ten Indian effects (1998–2026) the pooled strength falls {abs(life['per_decade']):.2f} SD per decade "
                                   f"(95% CI {life['ci95'][0] * 10:.2f} to {life['ci95'][1] * 10:.2f}; one-sided p {life['p_one_sided']:.3f}).")

    t = surv["H4_4_tax"]
    names = {"window": "Expiry window", "tom": "Turn of the month", "day1": "Day after expiry"}
    rows = ["| Strategy | Before tax | Hold, before tax | After tax | Hold, after tax | Edge a year before → after tax |", "|---|---|---|---|---|---|"]
    for k, r in t.items():
        rows.append(f"| {names.get(k, k)} | {r['pre_tax_strategy_x']:.2f}× | {r['pre_tax_hold_x']:.2f}× | {r['after_tax_strategy_x']:.2f}× | "
                    f"{r['after_tax_hold_x']:.2f}× | {100 * r['edge_pre_tax_cagr']:+.1f} → {100 * r['edge_after_tax_cagr']:+.1f} pts |")
    b["tax"] = "\n".join(rows) + f"\n\n{surv['market']}, {surv['from']} to {surv['to']}."

    rows = ["| Creator | Calls | Graded | Right | Always long | Luck p | Verdict |", "|---|---|---|---|---|---|---|"]
    for c in board:
        rows.append(f"| {c['channel']} | {c['calls']} | {c['graded']} | {c['hit_rate']:.0%} | {'–' if c['baseline'] is None else format(c['baseline'], '.0%')} | "
                    f"{'–' if c['p'] is None else format(c['p'], '.2f')} | {c['verdict']} |")
    b["creators"] = "\n".join(rows)

    preds = [r for r in ledger if r["body"].get("type") == "prediction"]
    results = [r for r in ledger if r["body"].get("type") == "result"]
    b["ledger"] = (f"The ledger holds {len(preds)} predictions and {len(results)} graded results, the first entered on "
                   f"{ledger[0]['body'].get('at', '')[:10]}; every line carries the SHA-256 of the line before.")
    return b


def render(text: str, b: dict[str, str]) -> str:
    def rep(m):
        name = m.group(1)
        if name not in b:
            raise KeyError(f"no generator for block {name}")
        return f"<!-- BEGIN:{name} -->\n{b[name]}\n<!-- END:{name} -->"
    return re.sub(r"<!-- BEGIN:([a-z_]+) -->.*?<!-- END:\1 -->", rep, text, flags=re.S)


def main() -> int:
    old = PAPER.read_text()
    new = render(old, blocks())
    if "--check" in sys.argv:
        if new != old:
            print("paper/working-paper.md is out of date: run python paper/build.py")
            return 1
        return 0
    PAPER.write_text(new)
    print("paper/working-paper.md updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
