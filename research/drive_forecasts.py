"""Score every dated forecast in the 2024–26 Google Drive research folder against real prices.

Inputs (transcribed from the Drive export; see research/DRIVE_FORECASTS.md for where each came from):
    research/drive_forecasts/forecasts.csv       price, direction and range forecasts for five NSE stocks
    research/drive_forecasts/listed_events.csv   the planetary-event calendar for 2025–2030 the forecasts relied on,
                                                 with the average returns the folder claimed after each event type
Prices: data/stocks/*.csv from research/fetch_stocks.py (Yahoo, split/bonus adjusted, with daily high/low);
Nifty 50 from Yahoo (^NSEI). Event truth: research/out/planet_events.csv from research/ephemeris.py (eclipses checked against NASA's
catalogue in tests/test_ephemeris.py).

Scoring rules (fixed before looking at the outcomes):
  year_high / year_low   actual = highest intraday high / lowest intraday low in the calendar year (to the last
                         price if the year isn't over). Hit if within 10% of the forecast. Month hit if the
                         extreme fell in the forecast month.
  bull / bear            sign of the return from the last close on or before the date the forecast was made,
                         to its window end (or the last price if open); also at 6 and 12 months, and vs the Nifty.
  reach_above            hit if any close reached the level inside the window. Missed if the window ended
                         without it. Open-ended targets are reported as reached / not yet.
  stay_above             wrong as soon as a close falls below the level.
  range                  held if no close went more than 5% beyond either edge; wrong as soon as one did. Also the
                         share of closes inside the band.
  reach_below            hit if any close fell to the level inside the window.
  low_near               the lowest close in the window vs the forecast low; hit if within 10%.
  turn_near              "a top/turn around <date>": hit if a swing point lies within 5 trading days of it. Reported
                         with the share of all days that have one, since a hit is often luck.
  monthly_bb_lower       hit if a monthly low touched the 20-month, 2-sigma lower Bollinger band in the window.
  low_in_window          open until the window ends.
Event checks:
  dates      each listed event is matched to the nearest real event of the same kind (generously: for
             "Earth–X" and "Saturn–Sun" events either a Sun–X conjunction or opposition counts).
  turns      is there a swing high or low (a close that is the highest or lowest of the 10 trading days either
             side) within 3 trading days of the event? Compared with the share of all days that have one.
  returns    1-week and 1-month returns of Amara Raja after each listed event, against the claimed averages.

    .venv/bin/python research/drive_forecasts.py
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
sys.path.insert(0, str(ROOT / "research"))
from cycles.sources import yahoo_daily  # noqa: E402

IN = ROOT / "research" / "drive_forecasts"
OUT = ROOT / "research" / "out" / "drive_forecasts_scored.json"
SYMBOL = {"ARE&M": "ARE&M.NS", "CASTROLIND": "CASTROLIND.NS", "DCBBANK": "DCBBANK.NS",
          "GULFOILLUB": "GULFOILLUB.NS", "SYMPHONY": "SYMPHONY.NS",
          # only in the 2024 decks; fetched here so the dashboards' five-stock list stays as it is
          "ENGINERSIN": "ENGINERSIN.NS", "VINDHYATEL": "VINDHYATEL.NS", "YESBANK": "YESBANK.NS"}
NEAR_PCT = 0.10       # year high/low within 10% counts as a hit
RANGE_SLACK = 0.05    # a range breaks when a close is more than 5% outside it
SWING_HALF = 10       # swing point: extreme close of +/-10 trading days
TURN_WINDOW = 3       # event "hits" a turn if one is within +/-3 trading days
TURN_NEAR = 5         # a forecast "turn around <date>" hits if a swing point is within +/-5 trading days


def load_stock(code: str) -> pd.DataFrame:
    path = ROOT / "data" / "stocks" / f"{SYMBOL[code].replace('&', 'and')}.csv"
    if not path.exists():
        from fetch_stocks import fetch
        path.parent.mkdir(parents=True, exist_ok=True)
        fetch(SYMBOL[code])[0].to_csv(path)
    d = pd.read_csv(path, index_col=0, parse_dates=True)
    d = d[d["volume"].fillna(0) > 0]  # zero-volume rows are stale quotes
    return d[["close", "high", "low"]].dropna()


def entry(px: pd.Series, date) -> tuple[pd.Timestamp, float]:
    pos = px.index.searchsorted(pd.Timestamp(date), side="right") - 1
    return px.index[pos], float(px.iloc[pos])


def ret_after(px: pd.Series, date, n: int):
    pos = px.index.searchsorted(pd.Timestamp(date), side="right") - 1
    if pos < 0 or pos + n >= len(px):
        return None
    return float(px.iloc[pos + n] / px.iloc[pos] - 1)


def score_forecast(f, d: pd.DataFrame, nifty: pd.Series, last: pd.Timestamp) -> dict:
    kind = f["kind"]
    start = pd.Timestamp(f["start"])
    end = last if f["end"] == "open" else pd.Timestamp(f["end"])
    over = end <= last
    w = d.loc[start:min(end, last)]
    r = {"id": f["id"], "made": f["made"], "stock": f["stock"], "kind": kind, "confidence": f["confidence"],
         "claim": f["claim"], "window": f"{start:%Y-%m-%d} to {'open' if f['end'] == 'open' else f['end']}"}
    if kind in ("year_high", "year_low"):
        hi = kind == "year_high"
        fc = float(f["hi"] if hi else f["lo"])
        s = w["high"] if hi else w["low"]
        actual, when = float(s.max() if hi else s.min()), (s.idxmax() if hi else s.idxmin())
        err = fc / actual - 1
        r.update(forecast=fc, actual=round(actual, 2), actual_date=f"{when:%Y-%m-%d}", error_pct=round(100 * err, 1),
                 forecast_month=int(f["month"]), month_hit=bool(when.month == int(f["month"])),
                 status="hit" if abs(err) <= NEAR_PCT else "miss", complete=bool(over or end.year < last.year))
    elif kind in ("bull", "bear"):
        sign = 1 if kind == "bull" else -1
        e_date, e_px = entry(d["close"], f["made"] if kind == "bull" else f["start"])
        x = d["close"].loc[:min(end, last)]
        ret = float(x.iloc[-1] / e_px - 1)
        _, n0 = entry(nifty, e_date)
        nret = float(nifty.loc[:x.index[-1]].iloc[-1] / n0 - 1)
        r.update(entry_date=f"{e_date:%Y-%m-%d}", entry_price=round(e_px, 2), to_date=f"{x.index[-1]:%Y-%m-%d}",
                 to_price=round(float(x.iloc[-1]), 2), return_pct=round(100 * ret, 1), nifty_return_pct=round(100 * nret, 1),
                 excess_vs_nifty_pct=round(100 * (ret - nret), 1),
                 return_6m_pct=None if (v := ret_after(d["close"], e_date, 126)) is None else round(100 * v, 1),
                 return_12m_pct=None if (v := ret_after(d["close"], e_date, 252)) is None else round(100 * v, 1),
                 status="hit" if sign * ret > 0 else "miss", complete=bool(over or f["end"] == "open"))
    elif kind == "reach_above":
        lvl = float(f["hi"])
        e_date, e_px = entry(d["close"], f["made"])
        reached = w[w["close"] >= lvl]
        best = float(w["close"].max()) if len(w) else float("nan")
        if len(reached):
            status = "hit"
        elif not len(w):
            status = "open"
        elif f["end"] == "open":
            status = "not yet"
        else:
            status = "miss" if over else "open"
        r.update(level=lvl, entry_price=round(e_px, 2), needed_gain_pct=round(100 * (lvl / e_px - 1), 1),
                 best_close=None if np.isnan(best) else round(best, 2),
                 reached_on=f"{reached.index[0]:%Y-%m-%d}" if len(reached) else None, status=status)
    elif kind == "reach_below":
        lvl = float(f["lo"])
        hit = w[w["close"] <= lvl]
        r.update(level=lvl, worst_close=round(float(w["close"].min()), 2),
                 reached_on=f"{hit.index[0]:%Y-%m-%d}" if len(hit) else None,
                 status="hit" if len(hit) else ("miss" if over and f["end"] != "open" else "not yet"))
    elif kind == "low_near":
        lvl = float(f["lo"])
        actual, when = float(w["close"].min()), w["close"].idxmin()
        err = lvl / actual - 1
        r.update(forecast=lvl, actual=round(actual, 2), actual_date=f"{when:%Y-%m-%d}", error_pct=round(100 * err, 1),
                 status="hit" if abs(err) <= NEAR_PCT else "miss")
    elif kind == "turn_near":
        c = d["close"]
        near = swing_flags(c).rolling(2 * TURN_NEAR + 1, center=True, min_periods=1).max().astype(bool)
        pos = c.index.searchsorted(start)
        base = float(near.loc[pd.Timestamp(f["made"]):last - pd.Timedelta(days=21)].mean())
        sw = swing_flags(c)
        lo_i, hi_i = max(pos - TURN_NEAR, 0), pos + TURN_NEAR + 1
        turns = [f"{t:%Y-%m-%d}" for t in c.index[lo_i:hi_i][sw.iloc[lo_i:hi_i].values]]
        r.update(target_date=f"{start:%Y-%m-%d}", swing_points_within=turns, base_rate_pct=round(100 * base, 1),
                 status="hit" if turns else "miss")
    elif kind == "monthly_bb_lower":
        m = d.resample("ME").agg({"close": "last", "low": "min"}).dropna()
        lower = m["close"].rolling(20).mean() - 2 * m["close"].rolling(20).std()
        touch = m.loc[start:min(end, last)]
        hit = touch[touch["low"] <= lower.loc[touch.index]]
        r.update(first_touch=f"{hit.index[0]:%Y-%m}" if len(hit) else None,
                 status="hit" if len(hit) else ("miss" if over else "open"))
    elif kind == "stay_above":
        lvl = float(f["lo"])
        below = w[w["close"] < lvl]
        r.update(level=lvl, worst_close=round(float(w["close"].min()), 2),
                 first_close_below=f"{below.index[0]:%Y-%m-%d}" if len(below) else None,
                 status="miss" if len(below) else ("hit" if over else "holding"))
    elif kind == "range":
        lo, hi = float(f["lo"]), float(f["hi"])
        c = w["close"]
        broke = c[(c < lo * (1 - RANGE_SLACK)) | (c > hi * (1 + RANGE_SLACK))]
        r.update(lo=lo, hi=hi, closes=int(len(c)), share_inside_pct=round(100 * float(((c >= lo) & (c <= hi)).mean()), 1),
                 min_close=round(float(c.min()), 2), max_close=round(float(c.max()), 2),
                 first_break=f"{broke.index[0]:%Y-%m-%d}" if len(broke) else None,
                 status="miss" if len(broke) else ("hit" if over else "holding"))
    elif kind == "low_in_window":
        r.update(status="open")
    else:
        raise ValueError(kind)
    return r


# ------------------------------------------------------------------ events

def real_candidates(ev: pd.DataFrame, name: str) -> pd.DataFrame:
    n = name.lower()
    for planet in ("mars", "jupiter", "saturn"):
        if n in (f"earth {planet} conjunction", f"earth {planet} opposition", f"{planet}–sun conjunction"):
            return ev[(ev["body"] == f"sun-{planet}") & ev["event"].isin(["Conjunction", "Opposition"])]
    pair = {"jupiter–saturn": "jupiter-saturn", "saturn–uranus": "saturn-uranus", "jupiter–uranus": "jupiter-uranus"}
    for k, body in pair.items():
        if n.startswith(k):
            return ev[(ev["body"] == body) & (ev["event"] == n.split()[-1].capitalize())]
    if n in ("solar eclipse", "lunar eclipse"):
        e = ev[ev["detail"].fillna("").str.startswith(n)]
        return e.assign(body="", event=e["detail"])
    if n == "saturn retrograde begins":
        return ev[(ev["body"] == "saturn") & (ev["event"] == "Retrograde station")]
    raise ValueError(name)


def check_dates(listed: pd.DataFrame, ev: pd.DataFrame) -> list[dict]:
    out = []
    for _, row in listed.iterrows():
        d = pd.Timestamp(row["listed_date"])
        cand = real_candidates(ev, row["event"])
        cand = cand[(cand["date"] - d).abs() <= pd.Timedelta(days=200)]
        if len(cand):
            best = cand.iloc[(cand["date"] - d).abs().argsort().iloc[0]]
            gap = int((best["date"] - d).days)
            out.append({"listed_date": f"{d:%Y-%m-%d}", "event": row["event"], "nearest_real": f"{best['date']:%Y-%m-%d}",
                        "real_event": f"{best['body']} {best['event']}".strip(), "days_off": gap, "ok": abs(gap) <= 3})
        else:
            out.append({"listed_date": f"{d:%Y-%m-%d}", "event": row["event"], "nearest_real": None,
                        "real_event": "none within 200 days", "days_off": None, "ok": False})
    return out


def swing_flags(close: pd.Series) -> pd.Series:
    roll = close.rolling(2 * SWING_HALF + 1, center=True)
    return ((close == roll.max()) | (close == roll.min())) & roll.count().eq(2 * SWING_HALF + 1)


def turn_test(dates: list[pd.Timestamp], close: pd.Series, lo: pd.Timestamp, hi: pd.Timestamp) -> dict:
    sw = swing_flags(close)
    near = sw.rolling(2 * TURN_WINDOW + 1, center=True, min_periods=1).max().astype(bool)
    near = near.loc[lo:hi]
    hits = n = 0
    for d in dates:
        if not (lo <= d <= hi):
            continue
        pos = near.index.searchsorted(d)
        if pos >= len(near):
            continue
        n += 1
        hits += bool(near.iloc[pos])
    base = float(near.mean())
    p = binomtest(hits, n, base, alternative="greater").pvalue if n else None
    return {"events": n, "with_turn": hits, "rate_pct": round(100 * hits / n, 1) if n else None,
            "base_rate_pct": round(100 * base, 1), "p_greater": None if p is None else round(float(p), 3)}


def main():
    fc = pd.read_csv(IN / "forecasts.csv", dtype=str).fillna("")
    stocks = {k: load_stock(k) for k in SYMBOL}
    last = min(s.index[-1] for s in stocks.values())
    five = ["ARE&M", "CASTROLIND", "DCBBANK", "GULFOILLUB", "SYMPHONY"]
    nifty = yahoo_daily("^NSEI", start="2024-01-01").dropna()
    scored = [score_forecast(f, stocks[f["stock"]], nifty, last) for _, f in fc.iterrows()]

    ev = pd.read_csv(ROOT / "research" / "out" / "planet_events.csv", parse_dates=["date"])
    listed = pd.read_csv(IN / "listed_events.csv", parse_dates=["listed_date"])
    dates = check_dates(listed, ev)

    made = pd.Timestamp("2025-05-06")
    lo_t, hi_t = made, last - pd.Timedelta(days=21)  # swing needs 10 trading days after
    listed_after = [pd.Timestamp(x) for x in listed["listed_date"] if pd.Timestamp(x) > made]
    real_after = sorted({pd.Timestamp(r["nearest_real"]) for r in dates if r["nearest_real"]
                         and pd.Timestamp(r["nearest_real"]) > made})
    turns = {k: {"listed_dates": turn_test(listed_after, s["close"], lo_t, hi_t),
                 "real_dates": turn_test(real_after, s["close"], lo_t, hi_t)} for k, s in stocks.items() if k in five}
    pooled = {}
    for which in ("listed_dates", "real_dates"):
        h = sum(turns[k][which]["with_turn"] for k in turns)
        n = sum(turns[k][which]["events"] for k in turns)
        b = float(np.mean([turns[k][which]["base_rate_pct"] for k in turns])) / 100
        pooled[which] = {"events": n, "with_turn": h, "rate_pct": round(100 * h / n, 1), "base_rate_pct": round(100 * b, 1),
                         "p_greater": round(float(binomtest(h, n, b, alternative="greater").pvalue), 3)}

    arem = stocks["ARE&M"]["close"]
    rets = []
    for _, row in listed.iterrows():
        d = pd.Timestamp(row["listed_date"])
        if d <= pd.Timestamp("2025-05-13") or pd.isna(row["claimed_1m_pct"]):
            continue
        w1, m1 = ret_after(arem, d, 5), ret_after(arem, d, 21)
        if m1 is None:
            continue
        rets.append({"listed_date": f"{d:%Y-%m-%d}", "event": row["event"],
                     "claimed_1w_pct": float(row["claimed_1w_pct"]), "actual_1w_pct": round(100 * w1, 2),
                     "claimed_1m_pct": float(row["claimed_1m_pct"]), "actual_1m_pct": round(100 * m1, 2)})
    all_m = arem.loc["2025-05-13":].pct_change(21).shift(-21).dropna()
    ret_summary = {"events": len(rets),
                   "claimed_avg_1m_pct": round(float(np.mean([r["claimed_1m_pct"] for r in rets])), 2) if rets else None,
                   "actual_avg_1m_pct": round(float(np.mean([r["actual_1m_pct"] for r in rets])), 2) if rets else None,
                   "actual_positive_1m": sum(r["actual_1m_pct"] > 0 for r in rets),
                   "all_days_avg_1m_pct": round(100 * float(all_m.mean()), 2),
                   "all_days_positive_1m_pct": round(100 * float((all_m > 0).mean()), 1)}

    months = [r for r in scored if r["kind"] in ("year_high", "year_low")]
    month_hits = {"forecasts": len(months), "month_right": sum(r["month_hit"] for r in months),
                  "expected_by_chance": round(len(months) / 12, 1),
                  "within_10pct": sum(r["status"] == "hit" for r in months),
                  "median_error_pct": round(float(np.median([r["error_pct"] for r in months])), 1)}
    tally = {}
    for r in scored:
        tally.setdefault(r["status"], 0)
        tally[r["status"]] += 1
    res = {"prices_to": f"{last:%Y-%m-%d}", "forecasts": len(scored), "tally": tally, "year_extremes": month_hits, "scored": scored,
           "event_dates": {"listed": len(dates), "within_3_days": sum(r["ok"] for r in dates), "rows": dates},
           "event_turns": {"by_stock": turns, "pooled": pooled, "period": f"{lo_t:%Y-%m-%d} to {hi_t:%Y-%m-%d}"},
           "event_returns": {"summary": ret_summary, "rows": rets}}
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False))

    print(f"Prices to {last:%Y-%m-%d}. {len(scored)} forecasts: {tally}")
    print("Year highs/lows:", month_hits)
    for r in scored:
        extra = {k: r[k] for k in ("forecast", "actual", "actual_date", "error_pct", "month_hit", "return_pct",
                                   "nifty_return_pct", "best_close", "reached_on", "share_inside_pct", "min_close",
                                   "max_close", "first_break", "first_close_below") if k in r}
        print(f"  {r['status']:8s} {r['id']:40s} {extra}")
    print(f"Event dates within 3 days: {res['event_dates']['within_3_days']}/{len(dates)}")
    for r in dates:
        print(f"  {'ok ' if r['ok'] else 'BAD'} {r['listed_date']} {r['event']:28s} -> {r['nearest_real']} {r['real_event']} ({r['days_off']})")
    print("Turns:", json.dumps(pooled))
    for k, v in turns.items():
        print(f"  {k:11s} listed {v['listed_dates']}  real {v['real_dates']}")
    print("Event returns:", ret_summary)
    for r in rets:
        print("  ", r)


if __name__ == "__main__":
    main()
