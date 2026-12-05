"""Relaxed, multi-method cycle scan (research/CYCLE_STRENGTH.md).

The repo's cycle tests stack five layers of strictness: (1) noise that keeps the market's momentum, (2) a family-wise
"strict bar" (a cycle must beat the best random peak at *any* period), (3) multiple-testing correction, (4) both halves,
(5) out of sample. This scan starts with all of them relaxed:
  - noise = plain random walk (returns shuffled, no momentum), which is the most lenient sensible null
  - each period judged only against noise at that same period (per-period 95% band, no family-wise bar)
  - periods up to half the sample (the repo stops at a third)
  - no correction across periods, methods or markets
and uses five different methods, so a cycle that is an artefact of one method can be told apart:
  M1 periodogram of the detrended log price (the repo's usual method)
  M2 Morlet wavelet, time-averaged power (less leakage, copes with drifting cycles)
  M3 phase consistency (Bartels-style): fit the cycle in 4 separate blocks; do the phases line up?
  M4 autocorrelation of the detrended log price at the cycle's lag
  M5 trough spacing (Hurst-style): lows found with a window of half the period; how regular are the gaps?
Then the strongest candidates are put back through each strictness layer one at a time.

Series: Sensex weekly (1997-), Nifty weekly (2007-), S&P 500 weekly (1950-), US real stocks monthly (Shiller 1871-2023),
gold weekly (2000-).

    .venv/bin/python research/cycle_strength.py     (~5 min) -> research/out/cycle_strength.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cycles import sources as S  # noqa: E402

RNG = np.random.default_rng(42)
N_SUR = 300
OUT = ROOT / "research" / "out" / "cycle_strength.json"


# ------------------------------------------------------------------ data

def series() -> dict[str, tuple[np.ndarray, pd.DatetimeIndex, str]]:
    out = {}
    for nm, sym, st in (("Sensex", "^BSESN", "1997-01-01"), ("Nifty", "^NSEI", "2007-01-01"),
                        ("S&P 500", "^GSPC", "1950-01-01"), ("Gold", "GC=F", "2000-01-01")):
        w = np.log(S.yahoo_daily(sym, start=st).dropna().resample("W-FRI").last().dropna())
        out[nm] = (w.values, w.index, "weeks")
    sh = S.shiller_monthly()["real_price"].dropna()
    out["US real stocks 1871-2023"] = (np.log(sh.values), sh.index, "months")
    return out


def detrend(y):
    t = np.arange(len(y))
    return y - np.polyval(np.polyfit(t, y, 1), t)


def surrogates(y, n, momentum=False):
    d = np.diff(y)
    out = []
    if momentum:
        dc = d - d.mean()
        phi = float(np.clip(np.corrcoef(dc[:-1], dc[1:])[0, 1], -0.95, 0.95))
        e = dc[1:] - phi * dc[:-1]
    for _ in range(n):
        if momentum:
            st = lfilter([1.0], [1.0, -phi], RNG.choice(e, size=len(d) + 100))[100:] + d.mean()
        else:
            st = RNG.permutation(d)
        out.append(np.concatenate([[y[0]], y[0] + np.cumsum(st)]))
    return out


# ------------------------------------------------------------------ the five methods (each returns a score per period)

def m1_periodogram(y, periods):
    z = detrend(y) * np.hanning(len(y))
    t = np.arange(len(y))
    return np.array([np.abs(np.sum(z * np.exp(-2j * np.pi * t / P))) ** 2 for P in periods])


def m2_wavelet(y, periods, w0=6.0):
    z = detrend(y)
    n = len(z)
    Z = np.fft.fft(z, 2 * n)
    k = np.fft.fftfreq(2 * n)
    out = []
    for P in periods:
        s = P * (w0 + np.sqrt(2 + w0 ** 2)) / (4 * np.pi)
        psi = np.pi ** -0.25 * np.exp(-0.5 * (s * 2 * np.pi * k - w0) ** 2) * (k > 0)
        W = np.fft.ifft(Z * psi * np.sqrt(2 * np.pi * s))[:n]
        edge = int(min(n // 3, 1.0 * P))                     # drop the cone of influence at both ends
        mid = W[edge:n - edge] if n - 2 * edge > 10 else W
        out.append(np.mean(np.abs(mid) ** 2) / s)
    return np.array(out)


def m3_phase(y, periods, blocks=4):
    z = detrend(y)
    n = len(z)
    L = n // blocks
    out = []
    for P in periods:
        if P > L / 1.5:
            out.append(np.nan)
            continue
        ph, amp = [], []
        for b in range(blocks):
            t = np.arange(b * L, (b + 1) * L)
            seg = z[t] - z[t].mean()
            X = np.column_stack([np.sin(2 * np.pi * t / P), np.cos(2 * np.pi * t / P)])
            c = np.linalg.lstsq(X, seg, rcond=None)[0]
            ph.append(np.arctan2(c[1], c[0]))
            amp.append(np.hypot(*c))
        out.append(np.abs(np.mean(np.exp(1j * np.array(ph)))))      # 1 = phases identical in every block
    return np.array(out)


def m4_acf(y, periods):
    z = detrend(y)
    z = z - z.mean()
    v = np.dot(z, z)
    return np.array([np.dot(z[:-int(P)], z[int(P):]) / v if int(P) < len(z) - 5 else np.nan for P in periods])


def m5_troughs(y, periods):
    out = []
    for P in periods:
        h = max(2, int(P // 2))
        s = pd.Series(y)
        lo = s.rolling(2 * h + 1, center=True).min()
        idx = np.where(s.values == lo.values)[0]
        if len(idx) < 5:
            out.append(np.nan)
            continue
        gaps = np.diff(idx)
        out.append(float(1 - min(1.0, np.std(gaps) / np.mean(gaps))) * float(np.exp(-abs(np.log(np.median(gaps) / P)))))
    return np.array(out)


METHODS = {"periodogram": m1_periodogram, "wavelet": m2_wavelet, "phase consistency": m3_phase, "autocorrelation": m4_acf, "trough spacing": m5_troughs}


def scan(y, unit, momentum=False, n_sur=N_SUR):
    n = len(y)
    lo = 8 if unit == "weeks" else 6
    periods = np.unique(np.round(np.geomspace(lo, n / 2, 70)).astype(int)).astype(float)
    sur = surrogates(y, n_sur, momentum)
    res = {}
    for name, f in METHODS.items():
        real = f(y, periods)
        sims = np.array([f(s, periods) for s in sur])
        with np.errstate(invalid="ignore"):
            band = np.nanpercentile(sims, 95, axis=0)
            pp = (np.sum(sims >= real, axis=0) + 1) / (n_sur + 1)               # per-period p (relaxed)
            ratio = real / band
            fam = float(np.nanpercentile(np.nanmax(sims / band, axis=1), 95))    # family-wise multiplier (strict)
        # local peaks of the ratio
        peaks = []
        order = np.argsort(-np.nan_to_num(ratio, nan=-9))
        for i in order:
            if not np.isfinite(ratio[i]):
                continue
            if all(max(periods[i], q["period"]) / min(periods[i], q["period"]) >= 1.25 for q in peaks):
                peaks.append({"period": float(periods[i]), "ratio": round(float(ratio[i]), 3), "p": round(float(pp[i]), 4),
                              "beats_family": bool(ratio[i] > fam)})
            if len(peaks) == 5:
                break
        res[name] = {"family_bar": round(fam, 3), "peaks": peaks, "periods": periods.tolist(),
                     "p_by_period": [round(float(x), 4) for x in pp]}
    return res


def consensus(all_res: dict) -> list[dict]:
    """Group candidate periods (±20%) across methods and markets; score = how many method-market pairs put a
    relaxed-significant peak (p < 0.05) there, in years."""
    cands = []
    for mk, (r, unit) in all_res.items():
        f = 52.18 if unit == "weeks" else 12.0
        for meth, v in r.items():
            for pk in v["peaks"]:
                if pk["p"] < 0.05:
                    cands.append({"years": pk["period"] / f, "market": mk, "method": meth, "ratio": pk["ratio"], "p": pk["p"], "family": pk["beats_family"]})
    cands.sort(key=lambda c: c["years"])
    groups = []
    for c in cands:
        for g in groups:
            if abs(np.log(c["years"] / g["center"])) < np.log(1.2):
                g["members"].append(c)
                g["center"] = float(np.exp(np.mean(np.log([m["years"] for m in g["members"]]))))
                break
        else:
            groups.append({"center": c["years"], "members": [c]})
    out = []
    for g in groups:
        mk = sorted({m["market"] for m in g["members"]})
        me = sorted({m["method"] for m in g["members"]})
        out.append({"cycle_years": round(g["center"], 2), "cycle_weeks": round(g["center"] * 52.18, 0), "markets": mk, "methods": me,
                    "support": len(g["members"]), "n_markets": len(mk), "n_methods": len(me),
                    "best_p": min(m["p"] for m in g["members"]), "any_beats_family_bar": any(m["family"] for m in g["members"]),
                    "members": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()} for m in g["members"]]})
    out.sort(key=lambda g: (-g["n_markets"] * g["n_methods"], g["best_p"]))
    return out


# ------------------------------------------------------------------ strictness ladder for the top candidates

def ladder(y, unit, years, f) -> dict:
    """Put one candidate cycle back through the strict layers (periodogram, its own period)."""
    P = years * f
    lo, hi = P / 1.2, P * 1.2
    per = np.geomspace(lo, hi, 7)
    def best_p(yy, momentum, n_sur=300):
        sur = surrogates(yy, n_sur, momentum)
        real = m1_periodogram(yy, per).max()
        sims = np.array([m1_periodogram(s, per).max() for s in sur])
        return float((np.sum(sims >= real) + 1) / (n_sur + 1))
    out = {"relaxed (shuffled noise, own period only)": best_p(y, False),
           "momentum noise": best_p(y, True)}
    # family-wise: does it beat the best random peak at any period?
    n = len(y)
    grid = np.unique(np.round(np.geomspace(8 if unit == "weeks" else 6, n / 2, 70)).astype(int)).astype(float)
    sur = surrogates(y, 200, True)
    sims = np.array([m1_periodogram(s, grid) for s in sur])
    band = np.percentile(sims, 95, axis=0)
    fam = np.percentile((sims / band).max(axis=1), 95)
    real = m1_periodogram(y, grid) / band
    near = (grid >= lo) & (grid <= hi)
    out["strict bar (beats best random peak anywhere)"] = bool(real[near].max() > fam) if near.any() else None
    out["strict bar ratio / needed"] = [round(float(real[near].max()), 2), round(float(fam), 2)] if near.any() else None
    h = n // 2
    out["first half p"] = best_p(y[:h], True, 200) if P < h / 2 else None
    out["second half p"] = best_p(y[h:], True, 200) if P < h / 2 else None
    # out of sample: fit the cycle on the first 2/3, forecast the next 13 steps' direction in the last 1/3
    s = int(n * 2 / 3)
    if P < s / 2:
        t = np.arange(n)
        tr = detrend(y[:s])
        X = np.column_stack([np.ones(s), np.sin(2 * np.pi * t[:s] / P), np.cos(2 * np.pi * t[:s] / P)])
        b = np.linalg.lstsq(X, tr, rcond=None)[0]
        fc = b[1] * np.sin(2 * np.pi * t[s:] / P) + b[2] * np.cos(2 * np.pi * t[s:] / P)
        h13 = 13 if unit == "weeks" else 3
        dp, da = fc[h13:] - fc[:-h13], y[s:][h13:] - y[s:][:-h13]
        hit = float(np.mean(np.sign(dp) == np.sign(da)))
        null = []
        for _ in range(500):
            ph = RNG.uniform(0, 2 * np.pi)
            f2 = b[1] * np.sin(2 * np.pi * t[s:] / P + ph) + b[2] * np.cos(2 * np.pi * t[s:] / P + ph)
            d2 = f2[h13:] - f2[:-h13]
            null.append(np.mean(np.sign(d2) == np.sign(da)))
        out["out of sample direction hit"] = round(hit, 3)
        out["out of sample p vs random phase"] = round(float((np.sum(np.array(null) >= hit) + 1) / 501), 3)
        out["always-up hit"] = round(float(np.mean(da > 0)), 3)
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items()}


def band_power_test(y, years, f, n_sur=500) -> dict:
    """Average periodogram power across +-20% of the period (no picking the exact best period), vs shuffled and
    momentum noise."""
    P = years * f
    band = np.geomspace(P / 1.2, P * 1.2, 15)
    real = m1_periodogram(y, band).mean()
    out = {}
    for lab, mom in (("shuffled noise", False), ("momentum noise", True)):
        sims = np.array([m1_periodogram(s, band).mean() for s in surrogates(y, n_sur, mom)])
        out[lab] = {"ratio_to_noise_median": round(float(real / np.median(sims)), 2), "p": round(float((np.sum(sims >= real) + 1) / (n_sur + 1)), 4)}
    return out


def calibrate(data, runs=10, n_sur=100) -> dict:
    """Run the whole relaxed scan + consensus on fake markets (each real series' returns shuffled), to see how much
    cross-method, cross-market 'agreement' pure luck produces."""
    tops, n_groups, hits = [], [], []
    for r in range(runs):
        fake = {}
        for nm, (y, idx, unit) in data.items():
            d = RNG.permutation(np.diff(y))
            fake[nm] = (np.concatenate([[y[0]], y[0] + np.cumsum(d)]), idx, unit)
        res = {nm: (scan(y, unit, n_sur=n_sur), unit) for nm, (y, idx, unit) in fake.items()}
        cons = consensus(res)
        tops.append(max(g["n_markets"] * g["n_methods"] for g in cons) if cons else 0)
        n_groups.append(sum(1 for g in cons if g["n_markets"] >= 3 and g["n_methods"] >= 3))
        hits.append(sum(1 for mk, (rr, _) in res.items() for m, v in rr.items() for p in v["peaks"] if p["p"] < 0.05))
        print(f"  calibration run {r + 1}: top agreement {tops[-1]}, groups with 3+ markets and 3+ methods {n_groups[-1]}, relaxed hits {hits[-1]}", flush=True)
    return {"runs": runs, "top_agreement_markets_x_methods": tops, "groups_3plus_markets_3plus_methods": n_groups, "relaxed_hits": hits}


def main() -> None:
    if "--calibrate" in sys.argv:
        data = series()
        prev = json.loads(OUT.read_text())
        real_hits = sum(1 for mk, v in prev["scan"].items() for m, r in v.items() for p in r["peaks"] if p["p"] < 0.05)
        cal = calibrate(data)
        cal["real_relaxed_hits"] = real_hits
        cal["real_top_agreement"] = max(g["n_markets"] * g["n_methods"] for g in prev["consensus"])
        cal["real_groups_3plus_3plus"] = sum(1 for g in prev["consensus"] if g["n_markets"] >= 3 and g["n_methods"] >= 3)
        bp = {}
        for g in prev["consensus"][:6]:
            bp[f"{g['cycle_years']}y"] = {mk: band_power_test(data[mk][0], g["cycle_years"], 52.18 if data[mk][2] == "weeks" else 12.0) for mk in g["markets"]}
        prev["calibration"] = cal
        prev["band_power"] = bp
        OUT.write_text(json.dumps(prev, indent=1))
        print(json.dumps({k: v for k, v in cal.items()}, indent=1))
        print(json.dumps(bp, indent=1))
        return
    data = series()
    all_res = {}
    for nm, (y, idx, unit) in data.items():
        print("…", nm, len(y), flush=True)
        all_res[nm] = (scan(y, unit), unit)
    cons = consensus(all_res)
    top = cons[:8]
    for g in top:
        g["ladder"] = {}
        for mk in g["markets"]:
            y, idx, unit = data[mk]
            g["ladder"][mk] = ladder(y, unit, g["cycle_years"], 52.18 if unit == "weeks" else 12.0)
    out = {"series": {k: [f"{v[1][0]:%Y-%m}", f"{v[1][-1]:%Y-%m}", len(v[0]), v[2]] for k, v in data.items()},
           "scan": {k: {m: {kk: vv for kk, vv in r.items() if kk in ("family_bar", "peaks")} for m, r in v[0].items()} for k, v in all_res.items()},
           "consensus": cons}
    OUT.write_text(json.dumps(out, indent=1))
    for g in cons[:12]:
        print(f"{g['cycle_years']:6.2f}y ({g['cycle_weeks']:.0f}w) markets {g['n_markets']} {g['markets']} methods {g['n_methods']} {g['methods']} "
              f"best p {g['best_p']} family {g['any_beats_family_bar']}")
    for g in top:
        print(g["cycle_years"], json.dumps(g["ladder"]))


if __name__ == "__main__":
    main()
