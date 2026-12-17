"""#1 The sealed forward ledger: dated predictions written down before the fact, hash-chained, then scored.

    .venv/bin/python research/ledger.py issue     add predictions for the next 45 days (skips ones already in the ledger)
    .venv/bin/python research/ledger.py resolve   score the ones whose window has closed
    .venv/bin/python research/ledger.py verify    recompute every hash
    .venv/bin/python research/ledger.py export    write dashboard/data/ledger.js (also done by the commands above)

research/ledger/predictions.jsonl is append-only. Each line is {"prev", "hash", "body"} with
hash = SHA-256(prev + body as canonical JSON), so editing any old line breaks every later hash. Someone with write access
could still rebuild the whole chain; pushing to GitHub is what pins it in time. Results are appended as new lines, never
written into the prediction.

Probabilities are the signal's past hit rate shrunk toward the base rate (as if 20 extra base-rate cases had been seen).
A 'control' prediction (a random window, drawn from the previous hash) is issued each month: it should score no better
than the base rate, and shows what luck looks like.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402

FILE = Path(__file__).resolve().parent / "ledger" / "predictions.jsonl"
PAGE = lab.ROOT / "dashboard" / "data" / "ledger.js"
PREREG = "2e43a03d31715376a23b5f1b9803cce8f2de45d1648ff5cdcec6b316c9d7114c"
AHEAD = 45
SHRINK = 20


# ------------------------------------------------------------------ chain

def canon(body: dict) -> str:
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(prev: str, body: dict) -> str:
    return hashlib.sha256((prev + canon(body)).encode()).hexdigest()


def read(file: Path = FILE) -> list[dict]:
    return [json.loads(x) for x in file.read_text().splitlines() if x.strip()] if file.exists() else []


def append(body: dict, file: Path = FILE) -> dict:
    rows = read(file)
    prev = rows[-1]["hash"] if rows else "0" * 64
    row = {"prev": prev, "hash": digest(prev, body), "body": body}
    file.parent.mkdir(exist_ok=True)
    with file.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=True) + "\n")
    return row


def verify(file: Path = FILE) -> tuple[bool, int]:
    """(ok, number of good lines before the first break)."""
    prev = "0" * 64
    rows = read(file)
    for i, r in enumerate(rows):
        if r["prev"] != prev or r["hash"] != digest(prev, r["body"]):
            return False, i
        prev = r["hash"]
    return True, len(rows)


# ------------------------------------------------------------------ windows: (kind, month or date) -> entry/exit closes

def window(spec: dict, days: pd.DatetimeIndex) -> tuple[int, int] | None:
    """Entry and exit positions (closes) on the real trading calendar, or None while the window is still open."""
    k = spec["kind"]
    if k in ("expiry_window", "day_after_expiry", "turn_of_month"):
        p = pd.Period(spec["month"], "M")
        if k == "turn_of_month":  # close before the last trading day of p -> 3rd close of p+1
            a = np.where(days.to_period("M") == p)[0]
            b = np.where(days.to_period("M") == p + 1)[0]
            return (int(a[-1] - 1), int(b[2])) if len(a) > 1 and len(b) >= 3 else None
        ex = [i for i in lab.nse_monthly_expiries(days) if days[i].to_period("M") == p]
        if not ex or days[-1] <= lab.nse_monthly_rule(p):
            return None
        if k == "day_after_expiry":
            return (ex[0], ex[0] + 1) if ex[0] + 1 < len(days) else None
        b = np.where(days.to_period("M") == p + 1)[0]
        return (ex[0], int(b[2])) if len(b) >= 3 else None
    if k in ("big_move", "control"):  # the first session on or after the date
        i = int(days.searchsorted(pd.Timestamp(spec["date"])))
        h = spec.get("sessions", 1)
        return (i - 1, i - 1 + h) if i - 1 + h < len(days) else None
    if k == "diwali":  # 2 sessions before Lakshmi Puja to 5 after (the Cycle Court's H10.3 surprise)
        i = int(days.searchsorted(pd.Timestamp(spec["date"])))
        return (i - 3, i + 5) if i + 5 < len(days) else None
    raise ValueError(k)


def outcome(spec: dict, px: pd.Series) -> dict | None:
    w = window(spec, px.index)
    if w is None:
        return None
    a, b = w
    r = float(np.log(px.iloc[b] / px.iloc[a]) * 100)
    out = {"entry": f"{px.index[a]:%Y-%m-%d}", "exit": f"{px.index[b]:%Y-%m-%d}", "return_pct": round(r, 3)}
    if spec["kind"] == "big_move":
        typical = float(np.log(px).diff().abs().iloc[a - 59:a + 1].median() * 100)
        return {**out, "typical_move_pct": round(typical, 3), "hit": int(abs(r) > typical)}
    return {**out, "hit": int(r > 0)}


# ------------------------------------------------------------------ probabilities from history

def _prob(hits: np.ndarray, base: float) -> float:
    return round(float((hits.sum() + SHRINK * base) / (len(hits) + SHRINK)), 3)


def _base_up(px: pd.Series, h: int) -> float:
    return float((px.shift(-h) / px - 1).dropna().gt(0).mean())


def window_history(kind: str, px: pd.Series) -> tuple[np.ndarray, np.ndarray, int]:
    hits, rets, lens = [], [], []
    for p in pd.period_range(px.index[0], px.index[-1], freq="M")[1:]:
        w = window({"kind": kind, "month": str(p)}, px.index)
        if w and w[0] > 0:
            r = np.log(px.iloc[w[1]] / px.iloc[w[0]]) * 100
            hits.append(r > 0)
            rets.append(r)
            lens.append(w[1] - w[0])
    return np.array(hits, float), np.array(rets), int(round(np.mean(lens)))


def event_history(dates, px: pd.Series, lag: int) -> np.ndarray:
    out = []
    for d in dates:
        d = pd.Timestamp(d) + pd.Timedelta(days=lag)
        if d <= px.index[70] or d > px.index[-1]:
            continue
        o = outcome({"kind": "big_move", "date": str(d.date())}, px)
        if o:
            out.append(o["hit"])
    return np.array(out, float)


# ------------------------------------------------------------------ issue

def candidates(now: pd.Timestamp, px: pd.Series, prev_hash: str) -> list[dict]:
    import flows_calendar as F
    end = now + pd.Timedelta(days=AHEAD)
    out = []
    names = {"expiry_window": ("Monthly expiry to the 3rd trading day of the next month", "Nifty is higher at the close of {m1}'s 3rd trading day than at the close of {m0}'s monthly expiry"),
             "day_after_expiry": ("Day after monthly expiry", "Nifty closes higher on the day after {m0}'s monthly expiry"),
             "turn_of_month": ("Turn of the month", "Nifty is higher at the close of {m1}'s 3rd trading day than two closes before the end of {m0}")}
    for kind, (signal, text) in names.items():
        hits, rets, h = window_history(kind, px)
        base = _base_up(px, h)
        for p in pd.period_range(now, end, freq="M"):
            start = lab.nse_monthly_rule(p) if kind != "turn_of_month" else pd.offsets.BMonthEnd().rollback(p.end_time.normalize()) - pd.offsets.BDay(1)
            if not now.normalize() < start <= end:
                continue
            out.append({"id": f"{kind}:{p}", "signal": signal, "claim": text.format(m0=p.strftime("%B %Y"), m1=(p + 1).strftime("%B %Y")),
                        "spec": {"kind": kind, "month": str(p)}, "opens": f"{start:%Y-%m-%d}", "prob": _prob(hits, base), "base": round(base, 3),
                        "history": {"n": len(hits), "hit_rate": round(float(hits.mean()), 3), "mean_pct": round(float(rets.mean()), 3)},
                        "usual_return_pct": round(float(np.log(px.iloc[-1] / px.iloc[0]) / (len(px) - 1) * h * 100), 3)})
    # event days: is the move bigger than the typical move of the past 60 days?
    EV = Path(__file__).resolve().parent / "events"
    hist = {"FOMC (next Indian day)": (pd.read_csv(EV / "fomc.csv")["date"], 1), "Union Budget": (F.BUDGETS, 0),
            "US option expiry (next Indian day)": ([lab._nth_weekday(p, 4, 3) for p in pd.period_range("2008-01", px.index[-1], freq="M")], 3),
            "RBI policy": (pd.read_csv(EV / "rbi_policy.csv")["date"], 0)}
    for e in json.loads((lab.OUT / "vol_calendar.json").read_text())["storm_calendar"]:
        d = pd.Timestamp(e["date"])
        if e["kind"] not in hist or not now.normalize() < d <= end:
            continue
        dates, lag = hist[e["kind"]]
        x = event_history(dates, px, lag)
        out.append({"id": f"big_move:{e['kind']}:{d:%Y-%m-%d}", "signal": f"Bigger move: {e['kind']}",
                    "claim": f"{e['label']}: the Nifty moves more than its typical daily move of the past 60 sessions on {d:%d %b %Y} (or the next session)",
                    "spec": {"kind": "big_move", "date": f"{d:%Y-%m-%d}"}, "opens": f"{d:%Y-%m-%d}", "prob": _prob(x, 0.5), "base": 0.5,
                    "history": {"n": len(x), "hit_rate": round(float(x.mean()), 3)}})
    import nifty_deep as ND
    ev = pd.read_csv(lab.OUT / "planet_events.csv", parse_dates=["date"])
    puja = [pd.Timestamp(d) for d in ND.diwali_dates(ev)]
    for d in puja:
        start = d - pd.offsets.BDay(3)
        if now.normalize() < start <= end:
            o = [outcome({"kind": "diwali", "date": str(x.date())}, px) for x in puja if px.index[10] < x < px.index[-1]]
            x = np.array([q["hit"] for q in o if q], float)
            b = _base_up(px, 8)
            out.append({"id": f"diwali:{d.year}", "signal": "Diwali window", "claim": f"Nifty rises from 3 sessions before Diwali ({d:%d %b %Y}) to 5 sessions after",
                        "spec": {"kind": "diwali", "date": f"{d:%Y-%m-%d}"}, "opens": f"{start:%Y-%m-%d}", "prob": _prob(x, b), "base": round(b, 3),
                        "history": {"n": len(x), "hit_rate": round(float(x.mean()), 3)},
                        "usual_return_pct": round(float(np.log(px.iloc[-1] / px.iloc[0]) / (len(px) - 1) * 8 * 100), 3)})
    # control: one random 4-session window per month, drawn from the chain's own last hash
    p = pd.Period(now, "M") + 1
    k = int(prev_hash[:8], 16) % 18
    d = pd.bdate_range(p.start_time, periods=k + 1)[-1]
    if d <= end:
        b = _base_up(px, 4)
        out.append({"id": f"control:{p}", "signal": "Control: random window", "claim": f"Nifty rises over the 4 sessions from {d:%d %b %Y} (picked at random; expected to show no skill)",
                    "spec": {"kind": "control", "date": f"{d:%Y-%m-%d}", "sessions": 4}, "opens": f"{d:%Y-%m-%d}", "prob": round(b, 3), "base": round(b, 3),
                    "usual_return_pct": round(float(np.log(px.iloc[-1] / px.iloc[0]) / (len(px) - 1) * 4 * 100), 3)})
    return sorted(out, key=lambda c: c["opens"])


def issue() -> None:
    now = pd.Timestamp.now()
    if not read():
        append({"type": "genesis", "at": now.isoformat(timespec="seconds"), "prereg_sha256": PREREG,
                "note": "SHA-256 of research/PREREGISTRATION.md as first written, before the deviations were appended"})
    rows = read()
    have = {r["body"].get("id") for r in rows}
    for c in candidates(now, lab.nifty(), rows[-1]["hash"]):
        if c["id"] not in have:
            append({"type": "prediction", "at": now.isoformat(timespec="seconds"), "market": "Nifty 50", **c})
            print(f"  + {c['opens']}  {c['prob']:.0%} (base {c['base']:.0%})  {c['claim']}")


def resolve() -> None:
    px = lab.nifty()
    rows = read()
    done = {r["body"]["id"] for r in rows if r["body"]["type"] == "result"}
    for r in rows:
        b = r["body"]
        if b["type"] != "prediction" or b["id"] in done:
            continue
        o = outcome(b["spec"], px)
        if o is None:
            continue
        append({"type": "result", "id": b["id"], "at": pd.Timestamp.now().isoformat(timespec="seconds"), **o,
                "brier": round((b["prob"] - o["hit"]) ** 2, 4), "brier_base": round((b["base"] - o["hit"]) ** 2, 4)})
        print(f"  {'hit ' if o['hit'] else 'miss'} {o['return_pct']:+.2f}%  {b['claim']}")


def export() -> None:
    rows = read()
    PAGE.write_text("window.LEDGER = " + json.dumps({"rows": [{"prev": r["prev"], "hash": r["hash"], "raw": canon(r["body"])} for r in rows]}) + ";\n")


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    ok, n = verify()
    if not ok:
        sys.exit(f"Chain broken at line {n + 1}. Nothing was changed.")
    if cmd == "issue":
        issue()
    elif cmd == "resolve":
        resolve()
    elif cmd not in ("verify", "export"):
        sys.exit(__doc__)
    export()
    print("chain ok:", verify())


if __name__ == "__main__":
    main()
