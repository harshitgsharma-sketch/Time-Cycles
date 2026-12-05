"""Every test in the repo on one leaderboard, ranked by raw (uncorrected) strength (research/CYCLE_STRENGTH.md).

Walks every JSON result in research/out (plus the sector test grid and the main dashboard's claims), collects each
p-value under its path, and ranks them with no correction at all. Then counts how many "hits" there are against how many
luck alone would give, so the relaxed view and the strict view can be compared directly.

    .venv/bin/python research/effect_leaderboard.py    -> research/out/effect_leaderboard.json
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTD = ROOT / "research" / "out"
SKIP_KEYS = {"p_adj", "p_holm", "p_holm_all", "q_bh", "p_coin", "p_adj_holm"}
SKIP_FILES = {"effect_leaderboard.json", "cycle_strength.json", "sector_deep.json", "results.json"}
P_KEY = re.compile(r"^(p|p_.*|p\d+m|fisher_p)$")


def walk(obj, path, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and P_KEY.match(str(k)) and k not in SKIP_KEYS and 0 <= v <= 1:
                out.append((path, str(k), float(v)))
            elif isinstance(v, (dict, list)):
                walk(v, path + [str(k)], out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:200]):
            if isinstance(v, (dict, list)):
                walk(v, path + [str(i)], out)


def main() -> None:
    rows = []
    for f in sorted(OUTD.glob("*.json")):
        if f.name in SKIP_FILES:
            continue
        hits = []
        walk(json.loads(f.read_text()), [], hits)
        for path, k, p in hits:
            rows.append({"source": f.stem, "test": " / ".join(path[-3:]) + f" [{k}]", "p": p})
    # the Nifty deep dive (36-year NSE data) and the sector grid
    r = json.loads((OUTD / "results.json").read_text())
    hits = []
    walk({k: r[k] for k in ("patterns", "gann", "planets", "regular_lows") if k in r}, [], hits)
    for path, k, p in hits:
        rows.append({"source": "nifty_deep (1990-2026)", "test": " / ".join(path[-3:]) + f" [{k}]", "p": p})
    sec = pd.read_csv(OUTD / "sector_tests.csv")
    for _, s in sec.iterrows():
        rows.append({"source": "sector_tests", "test": f"{s['sector']} {s['version']}: {s['test']}", "p": float(s["p"])})
    # main dashboard claims
    hub = json.loads(re.search(r"=\s*(\{.*\})\s*;?\s*$", (ROOT / "dashboard" / "data" / "hub.js").read_text(), re.S).group(1))
    strength = []
    for c in hub["claims"]:
        m = c.get("metric") or {}
        if m.get("kind") == "p" and m.get("value") is not None:
            rows.append({"source": "dashboard claims", "test": f"{c['id']}: {c['claim']}", "p": float(m["value"])})
        if m.get("kind") == "strength":
            strength.append({"claim": c["claim"], "strength": round(m["value"], 2), "strict_bar": round(m["bar"], 2),
                             "relaxed_pass (beats its own period's band)": m["value"] > 1, "strict_pass": m["value"] > m["bar"]})
    df = pd.DataFrame(rows).drop_duplicates(["source", "test"])
    df["p"] = df["p"].clip(lower=1e-6)
    df = df.sort_values("p")
    n = len(df)
    summ = {"tests": n, "p<0.05": int((df.p < 0.05).sum()), "expected_by_luck_0.05": round(0.05 * n, 1),
            "p<0.01": int((df.p < 0.01).sum()), "expected_by_luck_0.01": round(0.01 * n, 1),
            "p<0.001": int((df.p < 0.001).sum()), "expected_by_luck_0.001": round(0.001 * n, 1)}
    # Benjamini-Hochberg across everything
    ps = df["p"].values
    order = np.argsort(ps)
    q = np.empty(n)
    run = 1.0
    for rank, i in reversed(list(enumerate(order, start=1))):
        run = min(run, ps[i] * n / rank)
        q[i] = run
    df["q_all"] = q
    summ["survive_fdr_10pct_across_everything"] = int((df.q_all < 0.10).sum())
    out = {"summary": summ, "by_source": df.groupby("source")["p"].agg(lambda s: f"{(s < 0.05).sum()}/{len(s)}").to_dict(),
           "top50": df.head(50).round(5).to_dict("records"), "dashboard_cycle_strengths": strength}
    (OUTD / "effect_leaderboard.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summ, indent=1))
    print(json.dumps(out["by_source"], indent=1))
    print(df.head(40).to_string(max_colwidth=90))
    print(pd.DataFrame(strength).to_string())


if __name__ == "__main__":
    main()
