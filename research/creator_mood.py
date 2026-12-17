"""#8 A mood index from video titles. Pre-registered (H8.1-H8.3).

Input: research/events/creator_titles_scored.csv (channel, date, score). Titles were listed in the browser and scored there by
mood_lexicon.py's word list, fixed before any title was seen. Every 8th video's publish date was read from its page; the
videos between two dated ones are spread evenly between them (typical gap: days), so weekly buckets carry a little blur.

Weekly mood = mean over channels active that week of that channel's mean title score, minus the channel's own past average
(expanding, past only), so a permanently gloomy channel doesn't count as news.

    .venv/bin/python research/creator_mood.py   -> research/out/creator_mood.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402

RNG = np.random.default_rng(808)
FILE = Path(__file__).resolve().parent / "events" / "creator_titles_scored.csv"


def weekly(min_channels: int = 2, max_gap: int = 21) -> pd.DataFrame:
    d = pd.read_csv(FILE, parse_dates=["date"])
    d = d[d.groupby("channel")["score"].transform(lambda x: (x != 0).mean()) >= 0.02]  # drop channels that never take a side
    d = d[d["gap_days"] <= max_gap]  # dates are interpolated: keep videos bracketed by two dated ones at most 3 weeks apart
    d["week"] = d["date"].dt.to_period("W-FRI").dt.end_time.dt.normalize()
    g = d.groupby(["channel", "week"])["score"].agg(["mean", "count"]).reset_index()
    g = g.sort_values(["channel", "week"])
    past = g.groupby("channel")["mean"].transform(lambda x: x.shift(1).expanding(8).mean())
    g["dev"] = g["mean"] - past
    g = g.dropna(subset=["dev"])
    w = g.groupby("week").agg(mood=("dev", "mean"), disagree=("dev", "std"), channels=("channel", "nunique"), videos=("count", "sum"))
    return w[w["channels"] >= min_channels]


def main() -> None:
    w = weekly()
    px = lab.nifty()
    lp = np.log(px)
    wk = lp.reindex(pd.date_range(lp.index[0], lp.index[-1]), method="ffill")
    at = lambda days: wk.reindex(w.index + pd.Timedelta(days=days)).values  # noqa: E731
    now = at(0)
    r = lp.diff()
    rv = (r.rolling(21).std() * np.sqrt(252) * 100).reindex(pd.date_range(lp.index[0], lp.index[-1]), method="ffill")
    X = pd.DataFrame({"mood": w["mood"], "past4": (at(-7) - at(-35)) * 100, "past4_now": (now - at(-28)) * 100,
                      "f4": (at(28) - now) * 100, "f8": (at(56) - now) * 100, "f12": (at(84) - now) * 100,
                      "disagree": w["disagree"], "rv": rv.reindex(w.index).values, "rv_next": rv.reindex(w.index + pd.Timedelta(days=30)).values}, index=w.index)
    z = lambda s: (s - s.mean()) / s.std()  # noqa: E731
    res = {"from": f"{w.index[0]:%Y-%m-%d}", "to": f"{w.index[-1]:%Y-%m-%d}", "weeks": len(w), "videos": int(w["videos"].sum()),
           "channels": pd.read_csv(FILE).groupby("channel").agg(videos=("date", "size"), first=("date", "min"), last=("date", "max"), mean=("score", "mean"), scored=("score", lambda x: float((x != 0).mean()))).round(3).reset_index().to_dict("records")}
    half = X.index[len(X) // 2]

    def reg(y, xs, lags):
        d = X[[y] + xs].dropna()
        A = np.column_stack([np.ones(len(d))] + [z(d[x]) for x in xs])
        return lab.ols_nw(z(d[y]).values, A, ["const"] + xs, lags=lags), d

    # H8.1 mood follows price (the 4 weeks ending before the week starts)
    f, _ = reg("mood", ["past4"], 6)
    hv = [float(X.loc[m, ["mood", "past4"]].corr().iloc[0, 1]) for m in (X.index < half, X.index >= half)]
    c = f["coef"]["past4"]
    res["H8_1"] = {"beta_sd": c["b"], "t": c["t"], "p_one_sided": c["p"] / 2 if c["b"] > 0 else 1 - c["p"] / 2, "halves_corr": hv, "n": f["n"]}
    # H8.2 contrarian after controlling for the past return; circular-shift null on mood
    res["H8_2"] = {}
    for h in (4, 8, 12):
        f, d = reg(f"f{h}", ["mood", "past4_now"], h + 2)
        b = f["coef"]["mood"]["b"]
        y, p4, m = z(d[f"f{h}"]).values, z(d["past4_now"]).values, z(d["mood"]).values
        null = []
        for _ in range(3000):
            s = int(RNG.integers(13, len(m) - 13))
            A = np.column_stack([np.ones(len(m)), np.roll(m, s), p4])
            null.append(np.linalg.lstsq(A, y, rcond=None)[0][1])
        hb = []
        for mk in (d.index < half, d.index >= half):
            A = np.column_stack([np.ones(mk.sum()), m[mk], p4[mk]])
            hb.append(float(np.linalg.lstsq(A, y[mk], rcond=None)[0][1]))
        hi, lo = d["mood"] >= d["mood"].quantile(.8), d["mood"] <= d["mood"].quantile(.2)
        res["H8_2"][f"{h} weeks"] = {"beta_sd": b, "p_hac_two_sided": f["coef"]["mood"]["p"], "p_shift": lab.perm_p(b, np.array(null), "less"), "halves": hb,
                                     "after_top_fifth_pct": float(d.loc[hi, f"f{h}"].mean()), "after_bottom_fifth_pct": float(d.loc[lo, f"f{h}"].mean()), "all_pct": float(d[f"f{h}"].mean()), "n": len(d)}
    # H8.3 disagreement -> next month's volatility, controlling for current volatility
    f, _ = reg("rv_next", ["disagree", "rv"], 8)
    c = f["coef"]["disagree"]
    res["H8_3"] = {"beta_sd": c["b"], "t": c["t"], "p_one_sided": c["p"] / 2 if c["b"] > 0 else 1 - c["p"] / 2, "n": f["n"]}
    ps = [res["H8_1"]["p_one_sided"], min(1, 3 * min(v["p_shift"] for v in res["H8_2"].values())), res["H8_3"]["p_one_sided"]]
    res["holm"] = dict(zip(["H8.1", "H8.2 (best horizon x3)", "H8.3"], lab.holm(ps)))
    m4 = w["mood"].rolling(4).mean()
    res["now"] = {"week": f"{m4.index[-1]:%Y-%m-%d}", "mood_4wk": float(m4.iloc[-1]), "percentile": float((m4.dropna() <= m4.iloc[-1]).mean())}
    res["series"] = {"week": [f"{d:%Y-%m-%d}" for d in w.index], "mood_4wk": [None if not np.isfinite(x) else round(float(x), 3) for x in m4]}
    print(json.dumps({k: v for k, v in res.items() if k != "series"}, indent=1))
    lab.save("creator_mood", res)


if __name__ == "__main__":
    main()
