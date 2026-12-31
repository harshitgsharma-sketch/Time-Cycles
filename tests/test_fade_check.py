"""T8: every claim that holds up has a fade check or a stated exemption, and the fade rule behaves."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import fade_check as FC  # noqa: E402


def _supported():
    t = (ROOT / "dashboard" / "data" / "hub.js").read_text()
    hub = json.loads(t[len("window.HUB = "):-2])
    return {f"{c['area']}-{c['id']}" for c in hub["claims"] if c["verdict"] == "supported"}


def test_every_supported_claim_is_checked_or_exempt():
    missing = _supported() - set(FC.PROBES) - set(FC.EXEMPT)
    assert not missing, f"add a fade probe or an exemption with a reason for: {sorted(missing)}"


def test_no_claim_is_both_probed_and_exempt():
    assert not set(FC.PROBES) & set(FC.EXEMPT)


def test_rule_on_planted_series():
    rng = np.random.default_rng(8)
    years = np.arange(1980, 2026)
    assert FC.assess(years, 10 - 0.2 * (years - 1980) + rng.normal(0, 1, len(years)))["verdict"] == "fading"
    assert FC.assess(years, 5 + rng.normal(0, 1, len(years)))["verdict"] == "steady"
    neg = FC.assess(years, -(10 - 0.2 * (years - 1980)) + rng.normal(0, 1, len(years)))  # a negative effect shrinking
    assert neg["verdict"] == "fading" and neg["direction"] == -1
    assert FC.assess(years[:5], np.ones(5))["verdict"] == "too few years"
