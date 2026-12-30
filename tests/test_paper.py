"""C10: the working paper's generated tables match the repository's results."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_paper_tables_are_current():
    r = subprocess.run([sys.executable, "paper/build.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_paper_says_it_is_a_draft():
    text = (ROOT / "paper" / "working-paper.md").read_text()
    assert "Draft, not submitted" in text
