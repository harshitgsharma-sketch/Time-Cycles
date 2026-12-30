"""Public timestamps for the forward ledger: proof that no entry was written after the fact.

The ledger's hash chain shows that old lines weren't edited, but someone with write access could rebuild the whole
chain later. Here the chain's latest hash is anchored in the Bitcoin blockchain through OpenTimestamps
(opentimestamps.org): only that 32-byte hash is sent to public calendar servers. Once the calendars' transaction
confirms (a few hours), the proof shows that line N, and so every line before it, existed by that block's time.

    python research/ledger_stamps.py stamp     write stamps/<lines>-<hash>.txt for the chain head and stamp it (needs `ots`)
    python research/ledger_stamps.py upgrade   complete pending proofs once Bitcoin has confirmed them (needs `ots`)
    python research/ledger_stamps.py verify    check every proof: it matches a line of the chain, and its Bitcoin
                                               attestation matches the block header on a public block explorer

`stamp` and `upgrade` use the opentimestamps-client command (`pip install opentimestamps-client`); the scheduled job
in .github/workflows/ledger.yml runs them after grading. `verify` needs the `opentimestamps` library and network
access to blockstream.info (or --explorer URL); no Bitcoin node is needed.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger as L  # noqa: E402

STAMPS = L.FILE.parent / "stamps"
EXPLORER = "https://blockstream.info/api"


def stamp_file(rows: list[dict] | None = None) -> Path | None:
    """The text file for the current chain head (created if new); None if the head already has one."""
    rows = L.read() if rows is None else rows
    if not rows:
        return None
    n, head = len(rows), rows[-1]["hash"]
    f = STAMPS / f"{n:05d}-{head[:16]}.txt"
    if f.exists():
        return None
    STAMPS.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"ledger": "research/ledger/predictions.jsonl", "lines": n, "head": head}) + "\n")
    return f


def stamp() -> None:
    f = stamp_file()
    if f is None:
        print("chain head already stamped")
        return
    subprocess.run(["ots", "stamp", str(f)], check=True)
    print(f"stamped {f.name}")


def upgrade() -> None:
    for p in sorted(STAMPS.glob("*.ots")):
        r = subprocess.run(["ots", "upgrade", str(p)], capture_output=True, text=True)
        print(f"{p.name}: {(r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else 'ok'}")
        bak = p.with_name(p.name + ".bak")
        if bak.exists():
            bak.unlink()  # ots keeps the old proof as .bak; git already has it


# ------------------------------------------------------------------ verify

def _attestations(ots_path: Path):
    from opentimestamps.core.notary import BitcoinBlockHeaderAttestation, PendingAttestation
    from opentimestamps.core.serialize import StreamDeserializationContext
    from opentimestamps.core.timestamp import DetachedTimestampFile
    with ots_path.open("rb") as fd:
        dtf = DetachedTimestampFile.deserialize(StreamDeserializationContext(fd))
    btc, pending = [], []
    for msg, att in dtf.timestamp.all_attestations():
        if isinstance(att, BitcoinBlockHeaderAttestation):
            btc.append((att.height, msg))
        elif isinstance(att, PendingAttestation):
            pending.append(att.uri)
    return dtf.file_digest, btc, pending


def _merkle_root(height: int, explorer: str) -> str:
    def get(path):
        with urllib.request.urlopen(urllib.request.Request(explorer + path, headers={"User-Agent": "time-cycles-ledger"}), timeout=30) as r:
            return r.read().decode()
    block = get(f"/block-height/{height}").strip()
    return json.loads(get(f"/block/{block}"))["merkle_root"]


def verify_one(txt: Path, rows: list[dict], merkle_root=_merkle_root, explorer: str = EXPLORER) -> dict:
    """{'file', 'status': 'confirmed' | 'pending' | 'bad', 'detail'}."""
    info = json.loads(txt.read_text())
    n, head = info["lines"], info["head"]
    if n > len(rows) or rows[n - 1]["hash"] != head:
        return {"file": txt.name, "status": "bad", "detail": f"line {n} of the chain doesn't have hash {head[:16]}..."}
    ots = txt.with_name(txt.name + ".ots")
    if not ots.exists():
        return {"file": txt.name, "status": "bad", "detail": "no .ots proof"}
    digest, btc, pending = _attestations(ots)
    if digest != hashlib.sha256(txt.read_bytes()).digest():
        return {"file": txt.name, "status": "bad", "detail": "the proof is for a different file"}
    for height, msg in btc:
        if merkle_root(height, explorer) == msg[::-1].hex():
            return {"file": txt.name, "status": "confirmed", "detail": f"lines 1-{n} existed by Bitcoin block {height}"}
        return {"file": txt.name, "status": "bad", "detail": f"attestation doesn't match block {height}"}
    return {"file": txt.name, "status": "pending", "detail": f"waiting for Bitcoin ({len(pending)} calendar(s)); run upgrade later"}


def verify(explorer: str = EXPLORER) -> list[dict]:
    rows = L.read()
    return [verify_one(t, rows, explorer=explorer) for t in sorted(STAMPS.glob("*.txt"))]


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if cmd == "stamp":
        stamp()
    elif cmd == "upgrade":
        upgrade()
    elif cmd == "verify":
        explorer = sys.argv[sys.argv.index("--explorer") + 1] if "--explorer" in sys.argv else EXPLORER
        res = verify(explorer)
        for r in res:
            print(f"{r['status']:<10} {r['file']}  {r['detail']}")
        if not res:
            print("no stamps yet")
        sys.exit(1 if any(r["status"] == "bad" for r in res) else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
