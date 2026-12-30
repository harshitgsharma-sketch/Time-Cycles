"""Provenance ledger for downloaded data.

data/ is a local cache and is not committed, so the repo alone can't say which version of a series produced a
published verdict. This module keeps two committed records:

  provenance/downloads.jsonl   append-only, hash-chained: one line per *new version* of a cached file
                               {file, url, fetched_at, sha256, bytes, last_date}. Re-downloading identical bytes adds
                               nothing.
  provenance/last_run.json     written by run.py: for each area, the cached files it read and their SHA-256, so a
                               published verdict can be matched to the exact inputs.

    .venv/bin/python -m cycles.provenance verify    recompute the chain
    .venv/bin/python -m cycles.provenance check     compare data/ with the latest recorded hash of each file
    .venv/bin/python -m cycles.provenance append-only OLD NEW
                                                    fail unless NEW keeps every line of OLD unchanged, in order
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "provenance" / "downloads.jsonl"
LAST_RUN = ROOT / "provenance" / "last_run.json"
ENABLED = os.environ.get("TIME_CYCLES_PROVENANCE", "1") != "0"  # tests and dry runs can switch recording off

USED: dict[str, str] = {}  # file name -> sha256 of the bytes read this process (filled by note_read)

_DATE = re.compile(rb"^(\d{4}-\d{2}-\d{2})", re.M)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canon(body: dict) -> str:
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _digest(prev: str, body: dict) -> str:
    return hashlib.sha256((prev + _canon(body)).encode()).hexdigest()


def read(file: Path = FILE) -> list[dict]:
    return [json.loads(x) for x in file.read_text().splitlines() if x.strip()] if file.exists() else []


def verify(file: Path = FILE) -> tuple[bool, int]:
    """(ok, number of good lines before the first break)."""
    prev = "0" * 64
    rows = read(file)
    for i, r in enumerate(rows):
        if r["prev"] != prev or r["hash"] != _digest(prev, r["body"]):
            return False, i
        prev = r["hash"]
    return True, len(rows)


def latest(file: Path = FILE) -> dict[str, dict]:
    """The most recent recorded version of each cached file."""
    return {r["body"]["file"]: r["body"] for r in read(file)}


def _last_date(data: bytes) -> str | None:
    """Last ISO date at the start of a line (CSV caches); None for other formats."""
    tail = data[-4096:]
    found = _DATE.findall(tail)
    return found[-1].decode() if found else None


def record(path: Path, url: str, data: bytes | None = None, file: Path = FILE) -> dict | None:
    """Note a fresh download of `path` from `url`. Appends a line only if the bytes differ from the last version."""
    if not ENABLED:
        return None
    data = path.read_bytes() if data is None else data
    h = sha256(data)
    USED[path.name] = h
    if latest(file).get(path.name, {}).get("sha256") == h:
        return None
    body = {"file": path.name, "url": _strip_volatile(url), "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sha256": h, "bytes": len(data), "last_date": _last_date(data)}
    rows = read(file)
    prev = rows[-1]["hash"] if rows else "0" * 64
    row = {"prev": prev, "hash": _digest(prev, body), "body": body}
    file.parent.mkdir(exist_ok=True)
    with file.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=True) + "\n")
    return row


def _strip_volatile(url: str) -> str:
    """Drop secrets and request-time parameters: an API key must never reach the ledger, and Yahoo's period2 (the
    request time) would make every fetch look like a new source."""
    url = re.sub(r"([?&])(api_key|apikey|token|key)=[^&]*&?", r"\1", url, flags=re.I)
    return re.sub(r"([?&])period2=\d+&?", r"\1", url).rstrip("&?")


def note_read(path: Path, data: bytes | None = None) -> None:
    """Remember the hash of a cached file an analysis read (for last_run.json)."""
    try:
        USED[path.name] = sha256(path.read_bytes() if data is None else data)
    except OSError:
        pass


def write_last_run(by_area: dict[str, dict[str, str]], generated: str, file: Path = LAST_RUN) -> None:
    known = latest()
    out = {"generated": generated, "areas": {a: [{"file": f, "sha256": h, "recorded": known.get(f, {}).get("sha256") == h}
                                                 for f, h in sorted(files.items())] for a, files in by_area.items()}}
    file.parent.mkdir(exist_ok=True)
    file.write_text(json.dumps(out, indent=1) + "\n")


def check(data_dir: Path) -> list[str]:
    """Files in data/ whose bytes differ from (or are missing in) the ledger."""
    known = latest()
    out = []
    for p in sorted(data_dir.iterdir()):
        if p.name.startswith("."):
            continue
        k = known.get(p.name)
        if k is None:
            out.append(f"unrecorded  {p.name}")
        elif k["sha256"] != sha256(p.read_bytes()):
            out.append(f"changed     {p.name} (ledger has {k['fetched_at']})")
    return out


def extends(old: str, new: str) -> bool:
    """True if `new` is `old` with lines added at the end and nothing else changed."""
    old_lines, new_lines = old.splitlines(), new.splitlines()
    return new_lines[:len(old_lines)] == old_lines


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    ok, n = verify()
    if cmd == "verify":
        print(f"chain ok: {n} lines" if ok else f"chain broken at line {n + 1}")
        sys.exit(0 if ok else 1)
    if cmd == "check":
        from .data import DATA_DIR
        for line in check(DATA_DIR):
            print(line)
        return
    if cmd == "append-only" and len(sys.argv) == 4:
        old, new = (Path(a).read_text() if Path(a).exists() else "" for a in sys.argv[2:4])
        if not extends(old, new):
            sys.exit(f"{sys.argv[3]} rewrites or drops lines of {sys.argv[2]}: these files are append-only")
        print(f"append-only ok: {len(new.splitlines()) - len(old.splitlines())} new lines")
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
