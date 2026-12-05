"""Score a market commentator's dated directional calls against what the index actually did.

Input: a CSV of calls (research/creator_calls/<name>_calls.csv) with columns
    date, video_id, call (bull/bear), index (NIFTY/BANKNIFTY/SPX), stated_horizon_days,
    target_kind (fall_pct / below / above / stop_above / stop_below, optional), target_level, target_days,
    confidence (high/medium), evidence
Each call is entered at the last close on or before its publish date (videos often go up on weekends or after hours).

Tests, for each horizon (10, 21, 63 trading days and the call's own stated horizon):
  - hit rate: the index moved the way the call said
  - always-long: share of the same dates on which simply being long was right
  - coin flip: one-sided binomial p against 50%
  - shuffled calls: permute the call directions across the same dates (keeps the bull/bear mix and
    the market path), 20,000 times; p = share of shuffles at least as good. This is the fair null.
  - signed return: mean(direction x return) vs mean(return) for always-long
Plus each stated target (a 6% fall, a level reached, a stop hit) checked over its window.

    .venv/bin/python research/creator_calls.py research/creator_calls/sharad_jhunjhunwala_calls.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles.sources import yahoo_daily  # noqa: E402

SYMBOLS = {"NIFTY": "^NSEI", "BANKNIFTY": "^NSEBANK", "SPX": "^GSPC"}
HORIZONS = [10, 21, 63]
N_SHUFFLE = 20_000
rng = np.random.default_rng(7)


def load_prices(indices):
    return {k: yahoo_daily(SYMBOLS[k], start="2017-01-01").dropna() for k in indices}


def entry_pos(px: pd.Series, date: pd.Timestamp) -> int:
    pos = px.index.searchsorted(date, side="right") - 1
    if pos < 0:
        raise ValueError(f"no price on or before {date}")
    return int(pos)


def forward(px: pd.Series, pos: int, h: int):
    if pos + h >= len(px):
        return None
    return px.iloc[pos + h] / px.iloc[pos] - 1


def check_target(px: pd.Series, pos: int, c) -> dict | None:
    kind = c.get("target_kind")
    if not isinstance(kind, str) or not kind:
        return None
    days = int(c["target_days"])
    lvl = float(c["target_level"])
    win = px.iloc[pos + 1: pos + 1 + days]
    complete = pos + days < len(px)
    p0 = px.iloc[pos]
    if kind == "fall_pct":
        worst = win.min() / p0 - 1
        hit = worst <= -lvl / 100
        detail = f"largest fall within {days} days: {worst:+.1%} (needed -{lvl:.0f}%)"
    elif kind == "below":
        hit = bool((win < lvl).any())
        detail = f"lowest close within {days} days: {win.min():,.0f} (needed below {lvl:,.0f})"
    elif kind == "above":
        hit = bool((win > lvl).any())
        detail = f"highest close within {days} days: {win.max():,.0f} (needed above {lvl:,.0f})"
    elif kind == "stop_above":  # a short with a stop: did price close above the stop first?
        hit = not bool((win > lvl).any())
        detail = f"highest close within {days} days: {win.max():,.0f} (stop {lvl:,.0f}); call holds if stop not hit"
    elif kind == "stop_below":
        hit = not bool((win < lvl).any())
        detail = f"lowest close within {days} days: {win.min():,.0f} (stop {lvl:,.0f}); call holds if stop not hit"
    else:
        raise ValueError(kind)
    return {"hit": bool(hit), "complete": bool(complete or hit), "detail": detail}


def score(dirs: np.ndarray, rets: np.ndarray) -> dict:
    n = len(rets)
    hits = int((np.sign(rets) == dirs).sum())
    long_hits = int((rets > 0).sum())
    signed = float((dirs * rets).mean())
    # shuffled-direction null: same dates, same bull/bear mix
    perm_hits = np.array([(np.sign(rets) == rng.permutation(dirs)).sum() for _ in range(N_SHUFFLE)])
    return {
        "n": n,
        "hits": hits,
        "hit_rate": hits / n,
        "always_long_rate": long_hits / n,
        "p_coin": binomtest(hits, n, 0.5, alternative="greater").pvalue,
        "p_shuffle": float((perm_hits >= hits).mean()),
        "signed_mean": signed,
        "long_mean": float(rets.mean()),
    }


def main(path: str):
    calls = pd.read_csv(path, parse_dates=["date"])
    calls = calls[calls["call"].isin(["bull", "bear"])].reset_index(drop=True)
    px = load_prices(calls["index"].unique())
    rows = []
    for _, c in calls.iterrows():
        s = px[c["index"]]
        pos = entry_pos(s, c["date"])
        r = {"date": c["date"].date().isoformat(), "video_id": c["video_id"], "call": c["call"],
             "index": c["index"], "confidence": c["confidence"], "entry_date": s.index[pos].date().isoformat(),
             "entry": round(float(s.iloc[pos]), 1), "evidence": c["evidence"]}
        for h in HORIZONS + [int(c["stated_horizon_days"])]:
            f = forward(s, pos, h)
            r[f"ret_{h}"] = None if f is None else round(float(f), 4)
        r["stated_h"] = int(c["stated_horizon_days"])
        r["ret_stated"] = r[f"ret_{r['stated_h']}"]
        r["target"] = check_target(s, pos, c)
        rows.append(r)
    df = pd.DataFrame(rows)
    df["dir"] = np.where(df["call"] == "bull", 1, -1)

    out = {"source": path, "n_calls": len(df), "n_bull": int((df.dir == 1).sum()), "n_bear": int((df.dir == -1).sum()),
           "horizons": {}, "by_confidence": {}, "by_side": {}, "calls": rows}
    for h in HORIZONS + ["stated"]:
        col = f"ret_{h}"
        d = df[df[col].notna()]
        out["horizons"][str(h)] = score(d["dir"].to_numpy(), d[col].to_numpy(float))
    for conf in ("high", "medium"):
        d = df[(df.confidence == conf) & df["ret_63"].notna()]
        if len(d):
            out["by_confidence"][conf] = score(d["dir"].to_numpy(), d["ret_63"].to_numpy(float))
    for side, dv in (("bull", 1), ("bear", -1)):
        for h in (21, 63):
            d = df[(df.dir == dv) & df[f"ret_{h}"].notna()]
            out["by_side"][f"{side}_{h}"] = {"n": len(d), "hits": int((np.sign(d[f"ret_{h}"]) == dv).sum()),
                                             "mean_ret": round(float(d[f"ret_{h}"].mean()), 4)}

    dest = ROOT / "research" / "out" / (Path(path).stem + "_scored.json")
    dest.write_text(json.dumps(out, indent=1, default=str))

    print(f"{len(df)} calls ({out['n_bull']} bull, {out['n_bear']} bear) -> {dest.relative_to(ROOT)}\n")
    print(f"{'horizon':>8} {'n':>3} {'hit':>6} {'long':>6} {'p_coin':>7} {'p_shuf':>7} {'signed':>8} {'long':>8}")
    for h, v in out["horizons"].items():
        print(f"{h:>8} {v['n']:>3} {v['hit_rate']:>6.0%} {v['always_long_rate']:>6.0%} {v['p_coin']:>7.2f} "
              f"{v['p_shuffle']:>7.2f} {v['signed_mean']:>+8.2%} {v['long_mean']:>+8.2%}")
    print("\nby side:", {k: f"{v['hits']}/{v['n']} (mean {v['mean_ret']:+.1%})" for k, v in out["by_side"].items()})
    print("by confidence (63d):", {k: f"{v['hits']}/{v['n']}" for k, v in out["by_confidence"].items()})
    print()
    for r in rows:
        t = r["target"]
        f = lambda x: "   n/a" if x is None else f"{x:+6.1%}"  # noqa: E731
        print(f"{r['date']} {r['call']:4} {r['index']:9} {r['entry']:>9,.0f}  10d {f(r['ret_10'])} 21d {f(r['ret_21'])} "
              f"63d {f(r['ret_63'])}" + (f"  TARGET {'HIT' if t['hit'] else ('MISSED' if t['complete'] else 'open')}: {t['detail']}" if t else ""))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "research" / "creator_calls" / "sharad_jhunjhunwala_calls.csv"))
