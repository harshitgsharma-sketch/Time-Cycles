"""Checks that the core statistics behave: real cycles found, noise mostly rejected."""
import numpy as np
import pandas as pd

from cycles.stats import (auroc, binom_ci, holm, permutation_gap, regularity_p,
                          spectral_test, swings)


def test_planted_cycle_is_found():
    rng = np.random.default_rng(1)
    t = np.arange(1000)
    y = np.cumsum(rng.normal(0, 0.02, 1000)) + 0.08 * np.sin(2 * np.pi * t / 40)
    res = spectral_test(y, "rw", n_sur=300, min_period=8, seed=2)
    top = res["peaks"][0]
    assert abs(top["period"] - 40) < 3
    assert top["beats_family"]


def test_random_walk_rarely_passes_strict_bar():
    rng = np.random.default_rng(3)
    hits = 0
    for i in range(40):
        y = np.cumsum(rng.normal(0, 0.02, 400))
        res = spectral_test(y, "rw", n_sur=200, min_period=8, seed=100 + i)
        hits += any(p["beats_family"] for p in res["peaks"])
    assert hits <= 6  # about 5% expected; allow sampling noise


def test_red_noise_sunspot_like_cycle():
    rng = np.random.default_rng(4)
    t = np.arange(300)
    y = 50 + 40 * np.sin(2 * np.pi * t / 11) + rng.normal(0, 10, 300)
    res = spectral_test(y, "ar1", n_sur=300, min_period=3, seed=5)
    assert abs(res["peaks"][0]["period"] - 11) < 1 and res["peaks"][0]["beats_family"]


def test_swings_alternate_and_respect_threshold():
    s = pd.Series([100, 120, 90, 95, 130, 100, 140], index=pd.date_range("2000", periods=7, freq="MS"))
    pts = swings(s, 0.15)
    kinds = [k for _, k, _ in pts]
    assert all(a != b for a, b in zip(kinds, kinds[1:]))
    # 100 -> 120 (+20%) confirms a trough at 100; then peak 120, trough 90, peak 130, trough 100.
    assert [(k, v) for _, k, v in pts] == [("trough", 100), ("peak", 120), ("trough", 90), ("peak", 130), ("trough", 100)]


def test_permutation_gap_detects_difference():
    rng = np.random.default_rng(6)
    v = np.concatenate([rng.normal(1, 1, 200), rng.normal(0, 1, 200)])
    g = np.array(["a"] * 200 + ["b"] * 200)
    gap, p = permutation_gap(v, g, "a", "b", n=2000)
    assert gap > 0.5 and p < 0.01


def test_holm_and_helpers():
    adj = holm([0.01, 0.04, 0.5])
    assert np.allclose(adj, [0.03, 0.08, 0.5])
    assert auroc([3, 4, 1, 2], [True, True, False, False]) == 1.0
    lo, hi = binom_ci(5, 100)
    assert lo < 0.05 < hi
    cv, p = regularity_p([0, 10, 20, 30, 40, 50])
    assert cv == 0 and p < 0.01
