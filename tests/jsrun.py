"""Run a browser JS file's pure functions from pytest: node in CI, macOS JavaScript for Automation locally."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest


def run_js(src: Path, body: str) -> dict:
    """body must end with an expression `JSON.stringify(out);`."""
    code = src.read_text() + "\n" + body
    if shutil.which("node"):
        res = subprocess.run(["node", "-e", code.replace("JSON.stringify(out);", "console.log(JSON.stringify(out));")],
                             capture_output=True, text=True, timeout=300)
    elif shutil.which("osascript"):
        res = subprocess.run(["osascript", "-l", "JavaScript", "-e", code], capture_output=True, text=True, timeout=300)
    else:
        pytest.skip("no JavaScript runtime")
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])
