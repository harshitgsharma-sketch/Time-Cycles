"""Rebuild the offline fixtures behind tests/test_golden_verdicts.py.

Runs every area and pre-registered study against a local data folder (normally the repo's data/ cache), records which cached files each
one opens, packs exactly those files into tests/fixtures/area_data.tar.xz, and freezes their verdicts in
tests/fixtures/golden_verdicts.json.

    .venv/bin/python tests/fixtures/make_fixtures.py            # uses data/
    .venv/bin/python tests/fixtures/make_fixtures.py --data /path/to/data

Only rebuild after a deliberate change to the data or the method, and say in the commit which verdicts moved.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE.parent))

import offline  # noqa: E402

TAR = HERE / "area_data.tar.xz"
GOLDEN = HERE / "golden_verdicts.json"


def _trim_silso(raw: bytes) -> bytes:
    """Keep whole years only, so area 10's "drop the current year" filter gives the same answer in any year."""
    rows = raw.decode().strip().splitlines()
    last = int(rows[-1].split(";")[0])
    full = [r for r in rows if int(r.split(";")[0]) < last] if sum(r.startswith(f"{last};") for r in rows) < 12 else rows
    return ("\n".join(full) + "\n").encode()


_LONG = re.compile(rb"-?\d+\.\d{7,}(?:e-?\d+)?")


def _shorten_floats(raw: bytes) -> bytes:
    """Yahoo prices are float32 written out at float64 length (997.5999755859375); keep the float32 value
    (997.6). This changes prices by under one part in ten million and roughly halves the archive."""
    return _LONG.sub(lambda m: str(np.float32(float(m.group()))).encode(), raw)


CLOSE_ONLY = {"world_twins"}  # studies that read nothing but closing prices


def _close_only(raw: bytes) -> bytes:
    """Keep the date and close columns of an OHLCV file, text unchanged."""
    lines = raw.decode().splitlines()
    head = lines[0].split(",")
    i = head.index("close")
    return ("\n".join(f"{r.split(',')[0]},{r.split(',')[i]}" for r in lines) + "\n").encode()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data"))
    src = Path(ap.parse_args().data).resolve()

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "data"
        shutil.copytree(src, work)
        f = work / "silso_monthly.csv"
        if f.exists():
            f.write_bytes(_trim_silso(f.read_bytes()))
        for f in list(work.glob("ohlcv_*.csv")) + list(work.glob("*_daily.csv")):
            f.write_bytes(_shorten_floats(f.read_bytes()))
        golden, used = offline.run_all(work, record=True)

        others = set().union(*(v for k, v in used.items() if k not in CLOSE_ONLY))
        for name in set().union(*(used.get(k, set()) for k in CLOSE_ONLY)) - others:
            if name.startswith("ohlcv_"):
                (work / name).write_bytes(_close_only((work / name).read_bytes()))

        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:xz", preset=9) as tar:
            for name in sorted(set().union(*used.values())):
                info = tar.gettarinfo(str(work / name), arcname=name)
                info.mtime, info.uid, info.gid, info.uname, info.gname = 0, 0, 0, "", ""
                with open(work / name, "rb") as fh:
                    tar.addfile(info, fh)
        TAR.write_bytes(buf.getvalue())

    GOLDEN.write_text(json.dumps({"calls": golden, "files": {k: sorted(v) for k, v in used.items()}}, indent=1, sort_keys=True) + "\n")
    print(f"{TAR.name}: {TAR.stat().st_size / 1e6:.1f} MB, {sum(len(v.get('claims', v)) for v in golden.values())} calls frozen")


if __name__ == "__main__":
    main()
