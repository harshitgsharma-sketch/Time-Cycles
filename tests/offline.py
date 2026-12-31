"""Run the area analyses against a fixed data folder with the network switched off.

Shared by tests/test_golden_verdicts.py and tests/fixtures/make_fixtures.py.
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDIES = ["cycle_court", "expiry_experiment", "world_twins", "effect_lifecycle", "survivor_stack",
           "vol_calendar", "fake_gurus", "creator_mood", "fade_check"]  # pre-registered studies (research/PREREGISTRATION.md)
AREAS = ["a1_lab", "a2_economic", "a3_credit", "a4_monetary", "a5_market", "a6_sentiment",
         "a7_sectors", "a8_demography", "a9_geopolitics", "a10_nature"]


_GUARD: list = []  # folders the analyses may write to while the guard is on; empty = guard off


def _no_repo_writes(event, args):
    """Audit hook: while an analysis runs offline it may not write into the repo (only into the fixture copy)."""
    if not _GUARD or event != "open" or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    mode, flags = args[1], args[2] or 0
    writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
        mode is None and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND))
    path = os.path.abspath(os.fsdecode(args[0]))
    if writing and path.startswith(str(ROOT) + os.sep) and not any(path.startswith(str(f)) for f in _GUARD):
        raise PermissionError(f"tests may not write into the repo: {path}")


sys.addaudithook(_no_repo_writes)


def _no_network(*args, **kwargs):
    raise OSError("network is off in tests: add the file to tests/fixtures/area_data.tar.xz")


@contextmanager
def offline_data(folder: Path):
    """Point every cache reader at `folder`, mark its files fresh, and block downloads."""
    for p in (ROOT, ROOT / "research"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import lab
    from cycles import data as D
    from cycles import sources as S

    now = time.time()
    for f in folder.iterdir():
        os.utime(f, (now, now))  # every cache check sees a fresh file, so nothing tries to refresh it
    saved = (D.DATA_DIR, S.DATA_DIR, S.REFRESH, lab.DATA, lab.save, urllib.request.urlopen)
    D.DATA_DIR = S.DATA_DIR = lab.DATA = folder
    S.REFRESH = False
    urllib.request.urlopen = _no_network
    lab.save = _capture  # studies hand their results back instead of overwriting research/out/
    _GUARD.append(folder.resolve())
    try:
        yield
    finally:
        _GUARD.clear()
        D.DATA_DIR, S.DATA_DIR, S.REFRESH, lab.DATA, lab.save, urllib.request.urlopen = saved


_SAVED: dict = {}


def _capture(name, obj):
    import lab
    _SAVED[name] = json.loads(json.dumps(lab._clean(obj)))


def area_verdicts(area: dict) -> dict:
    return {"status": area.get("status"), "claims": {c["id"]: c["verdict"] for c in area.get("claims", [])}}


def run_area(name: str) -> dict:
    return area_verdicts(importlib.import_module(f"areas.{name}").build())


def study_headlines(obj, path="") -> dict:
    """The headline calls of a pre-registered study: verdict labels, and whether each Holm-adjusted or
    one-sided p-value clears 0.05 (and whether a creator beats 95% of lucky guessers)."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}/{k}"
            if k == "verdict" and isinstance(v, str):
                out[p] = v
            elif k in ("p_holm", "p_one_sided") and isinstance(v, (int, float)):
                out[p] = "p<0.05" if v < 0.05 else "p>=0.05"
            elif k == "luck_percentile_hits" and isinstance(v, (int, float)):
                out[p] = "beats luck" if v >= 95 else "within luck"
            elif k == "holm" and isinstance(v, dict):
                out.update({f"{p}/{h}": "p<0.05" if x < 0.05 else "p>=0.05" for h, x in v.items() if isinstance(x, (int, float))})
            else:
                out.update(study_headlines(v, p))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(study_headlines(v, f"{path}[{i}]"))
    return out


def run_study(name: str) -> dict:
    _SAVED.pop(name, None)
    # Studies run as fresh scripts and some seed a module-level RNG at import (cycle_court, flows_calendar), so
    # reload them: otherwise whatever ran earlier in this process (e.g. tests/test_court.py) shifts the draws.
    importlib.reload(importlib.import_module("flows_calendar"))
    mod = importlib.reload(importlib.import_module(name))
    if hasattr(mod, "export_js"):
        mod.export_js = lambda *a, **k: None  # cycle_court also writes dashboard/data/court.js
    mod.main()
    return study_headlines(_SAVED[name])


def run_all(folder: Path, record: bool = False):
    """Every area's and study's frozen calls; with record=True also the cached files each one opened."""
    used: dict[str, set] = {}
    current = [None]
    prefix = str(folder.resolve())

    def hook(event, args):
        if record and event == "open" and current[0] and str(args[0]).startswith(prefix):
            used.setdefault(current[0], set()).add(Path(str(args[0])).name)

    if record:
        sys.addaudithook(hook)  # audit hooks can't be removed; `record` gates it
    out = {}
    with offline_data(folder.resolve()):
        for name in AREAS:
            current[0] = name
            out[name] = run_area(name)
        for name in STUDIES:
            current[0] = name
            out[name] = run_study(name)
        current[0] = None
    record = False
    return out, used
