"""Golden verdicts: a refactor that flips a published call fails here.

Each of the ten areas and eight of the pre-registered studies is re-run offline on the committed fixture data
(tests/fixtures/area_data.tar.xz, a frozen copy of the downloads) and its calls are compared with
tests/fixtures/golden_verdicts.json:
  - areas: the area status and every claim's verdict (holds up / partly / doesn't / ...)
  - studies: verdict labels, and whether each Holm-adjusted (or one-sided) p-value clears 0.05

If a change is meant to move a verdict, rebuild the fixtures with tests/fixtures/make_fixtures.py and say
in the commit which calls moved and why.
"""
import json
import tarfile
from pathlib import Path

import pytest

import offline

FIX = Path(__file__).resolve().parent / "fixtures"
GOLDEN = json.loads((FIX / "golden_verdicts.json").read_text())["calls"]

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    folder = tmp_path_factory.mktemp("data")
    with tarfile.open(FIX / "area_data.tar.xz") as tar:
        try:
            tar.extractall(folder, filter="data")
        except TypeError:  # Python without tarfile extraction filters
            tar.extractall(folder)
    return folder


def _diff(got, want):
    keys = sorted(set(got) | set(want))
    return [f"{k}: was {want.get(k)!r}, now {got.get(k)!r}" for k in keys if got.get(k) != want.get(k)]


@pytest.mark.parametrize("name", offline.AREAS)
def test_area_verdicts_hold(name, data):
    with offline.offline_data(data):
        got = offline.run_area(name)
    want = GOLDEN[name]
    assert got["status"] == want["status"], f"{name} status: was {want['status']!r}, now {got['status']!r}"
    assert not _diff(got["claims"], want["claims"]), "\n".join(_diff(got["claims"], want["claims"]))


@pytest.mark.parametrize("name", offline.STUDIES)
def test_study_calls_hold(name, data):
    with offline.offline_data(data):
        got = offline.run_study(name)
    assert got, f"{name} produced no headline calls"
    assert not _diff(got, GOLDEN[name]), "\n".join(_diff(got, GOLDEN[name]))


def test_every_area_has_claims_or_is_a_method_page():
    for name in offline.AREAS:
        assert GOLDEN[name]["claims"] or GOLDEN[name]["status"] == "method", name
