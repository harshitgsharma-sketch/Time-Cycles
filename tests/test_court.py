import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import cycle_court as C  # noqa: E402

DAYS = pd.bdate_range("2000-01-03", periods=5000)


def _world(seed, bp):
    rng = np.random.default_rng(seed)
    mask = rng.random(len(DAYS)) < 0.2
    return mask, rng.normal(0, 100, len(DAYS)) + np.where(mask, bp, 0)


def test_a_large_planted_effect_holds_up():
    mask, r = _world(1, 25.0)
    assert C.judge(mask, r, DAYS, 1, "up", n_null=300)["verdict"] == "holds up"


def test_the_wrong_direction_never_holds_up():
    mask, r = _world(1, 25.0)
    assert C.judge(mask, r, DAYS, 1, "down", n_null=300)["verdict"] not in ("holds up", "partly")


def test_nothing_rarely_holds_up():
    held = sum(C.judge(*_world(s, 0.0), DAYS, 1, "up", n_null=200)["verdict"] == "holds up" for s in range(40))
    assert held <= 5


def test_too_few_days():
    mask = np.zeros(len(DAYS), bool)
    mask[:5] = True
    assert C.judge(mask, np.zeros(len(DAYS)), DAYS)["verdict"] == "too few days"
