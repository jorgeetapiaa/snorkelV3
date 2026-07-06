"""Behavioral verifier for the coil directed-graph node-labeling inference task.

Runs the agent's CLI on each held-out graph and checks the produced label array exactly
matches the reference. Each held-out graph is its own parametrized test; a passing run
requires every case to match.
"""

import json
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

APP = Path(os.environ.get("COIL_APP_DIR", "/app"))
ENTRY = APP / "coil" / "index.js"
CASES = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))["cases"]
TIMEOUT = 30


def _apply(graph):
    """Invoke the agent's CLI on one graph and return the parsed output object."""
    work = tempfile.mkdtemp(prefix="coil_")
    in_path = os.path.join(work, "in.json")
    out_path = os.path.join(work, "out.json")
    Path(in_path).write_text(json.dumps({"graph": graph}), encoding="utf-8")
    proc = subprocess.run(
        ["node", str(ENTRY), "apply", in_path, out_path],
        capture_output=True, text=True, timeout=TIMEOUT,
    )
    assert proc.returncode == 0, f"CLI exited {proc.returncode}: {proc.stderr!r}"
    return json.loads(Path(out_path).read_text(encoding="utf-8"))


def test_entry_present():
    """The agent's CLI entry point must exist."""
    assert ENTRY.exists(), f"missing CLI entry {ENTRY}"


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_case_matches_reference(case):
    """Held-out graph must label to exactly the reference array under the agent's rule."""
    got = _apply(case["input"])
    assert got.get("labels") == case["output"], f"{case['name']}: labels mismatch"
