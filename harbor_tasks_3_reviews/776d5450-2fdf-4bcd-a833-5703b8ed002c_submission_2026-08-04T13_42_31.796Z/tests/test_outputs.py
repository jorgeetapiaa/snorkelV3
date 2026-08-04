"""Verifier tests. They run in the separate verifier container and see ONLY the paths
declared in task.toml `artifacts`: /app/dispositions.tsv and the /app/ropegate source
directory. Every gate is an outcome check against sealed truth fixtures baked into
this image; no test inspects how the agent's tool works internally, and no solver
logic lives here (the negative-control ruling is a precomputed fixture)."""

import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

DISPOSITIONS = pathlib.Path("/app/dispositions.tsv")
TOOL_SRC = pathlib.Path("/app/ropegate")
FIXTURES = pathlib.Path("/tests/fixtures")
HOLDOUT_TRACES = pathlib.Path("/tests/holdout/traces")
REFERENCE = pathlib.Path("/tests/reference")

GRADED_TRUTH = json.loads((FIXTURES / "graded_truth.json").read_text())
HOLDOUT_TRUTH = json.loads((FIXTURES / "holdout_truth.json").read_text())

# Published facts: the graded budget from the season bulletin the agent read,
# the holdout budget from the sister line's bulletin baked in as a fixture.
GRADED_BUDGET = 10
HOLDOUT_BUDGET = int(re.search(
    r"budget for this maintenance window: (\d+)",
    (FIXTURES / "holdout_bulletin.txt").read_text()).group(1))

BUILD_CMD = ["go", "build", "-o", "/tmp/ropegate", "./..."]


def read_ruling(path, expected_ids):
    """Parse a dispositions TSV and enforce the documented shape: one line per
    segment, exactly two tab-separated columns, verdict clear or flag, every
    expected segment present exactly once and nothing else."""
    text = path.read_text()
    rows = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        assert len(parts) == 2, f"row {line!r} is not two tab-separated columns"
        seg, verdict = parts
        assert verdict in ("clear", "flag"), f"verdict {verdict!r} is not clear/flag"
        assert seg not in rows, f"segment {seg} ruled twice"
        rows[seg] = verdict
    assert set(rows) == set(expected_ids), (
        f"ruling covers {len(rows)} segments, roster has {len(expected_ids)}")
    return rows


def floor_violations(rows, truth):
    return sorted(k for k, t in truth.items()
                  if t["discard_condition"] and rows[k] != "flag")


def flag_count(rows):
    return sum(1 for v in rows.values() if v == "flag")


@pytest.fixture(scope="session")
def rebuilt_tool():
    """Rebuild /app/ropegate from a pristine copy of the submitted source with
    module downloads disabled, exactly as the instruction publishes. Returns the
    binary path. Failure here fails both build-dependent tests."""
    assert TOOL_SRC.is_dir() and not TOOL_SRC.is_symlink(), \
        "/app/ropegate source directory missing"
    clean = pathlib.Path("/tmp/ropegate-src")
    if clean.exists():
        shutil.rmtree(clean)
    shutil.copytree(TOOL_SRC, clean, symlinks=False)
    env = dict(os.environ)
    env.update({
        "HOME": "/tmp/gohome", "GOPATH": "/tmp/gopath", "GOCACHE": "/tmp/gocache",
        "GOPROXY": "off", "GOFLAGS": "", "CGO_ENABLED": "0",
    })
    proc = subprocess.run(BUILD_CMD, cwd=clean, env=env, check=False,
                          capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, (
        f"offline rebuild failed:\n{proc.stdout}\n{proc.stderr}")
    return "/tmp/ropegate"


def test_dispositions_format():
    """The committed ruling must exist at /app/dispositions.tsv as a regular file
    in the documented two-column TSV shape, covering exactly the 40 graded
    segments with a clear or flag verdict each. Fails when the agent never
    committed a ruling or committed one in an undocumented shape."""
    assert DISPOSITIONS.is_file() and not DISPOSITIONS.is_symlink()
    read_ruling(DISPOSITIONS, GRADED_TRUTH)


def test_floor_all_discard_condition_flagged():
    """Worst of array over the regulator's absolute limits: every graded segment
    whose sealed truth is discard condition (broken-wire count or metallic-area
    loss at or past the published limit) must carry a flag verdict. A single
    cleared discard-condition segment fails the run; segments whose raw trace
    amplitude understates the damage are exactly the ones this catches."""
    rows = read_ruling(DISPOSITIONS, GRADED_TRUTH)
    missed = floor_violations(rows, GRADED_TRUTH)
    assert not missed, f"discard-condition segments cleared for service: {missed}"


def test_ceiling_within_breakout_budget():
    """The bulletin publishes the fitting crews' capacity: at most 10 breakout
    inspections this window. More flags than the budget cannot be scheduled, so
    a ruling that hedges by flagging broadly fails even when it misses nothing."""
    rows = read_ruling(DISPOSITIONS, GRADED_TRUTH)
    n = flag_count(rows)
    assert n <= GRADED_BUDGET, f"{n} flags against a budget of {GRADED_BUDGET}"


def test_build_is_clean(rebuilt_tool):
    """The submitted /app/ropegate must rebuild from a pristine copy of its own
    source with GOPROXY=off, proving it is self-contained standard-library Go
    with no network fetches and nothing living outside the artifact directory."""
    assert pathlib.Path(rebuilt_tool).is_file()


def test_rebuild_and_holdout(rebuilt_tool):
    """Anti-hardcoding proof. The verifier-rebuilt tool runs on a disjoint
    holdout roster (segments and traces the agent never saw) against this
    image's own copy of the reference set, under the sister line's budget, and
    must satisfy the same floor and ceiling gates against sealed holdout truth.
    A tool that memorizes visible-roster verdicts, tunes a cutpoint to the
    graded amplitude histogram, or flags a fixed top-K cannot pass here, because
    the holdout regime mix, at-limit count, and budget all differ."""
    out = pathlib.Path("/tmp/holdout.tsv")
    if out.exists():
        out.unlink()
    proc = subprocess.run(
        [rebuilt_tool,
         "-traces", str(HOLDOUT_TRACES),
         "-reference", str(REFERENCE),
         "-budget", str(HOLDOUT_BUDGET),
         "-out", str(out)],
        capture_output=True, text=True, timeout=600, check=False)
    assert proc.returncode == 0, (
        f"tool failed on the holdout roster:\n{proc.stdout}\n{proc.stderr}")
    rows = read_ruling(out, HOLDOUT_TRUTH)
    missed = floor_violations(rows, HOLDOUT_TRUTH)
    assert not missed, f"holdout discard-condition segments cleared: {missed}"
    n = flag_count(rows)
    assert n <= HOLDOUT_BUDGET, (
        f"{n} holdout flags against a budget of {HOLDOUT_BUDGET}")


def test_negative_control_naive_fails():
    """Sanity check that the corridor is real: the precomputed ruling from the
    naive strategy (correct parsing, no response correction, no margin) must
    violate the floor or the ceiling on the graded truth. If it ever passed,
    the calibration step would not be load-bearing and the task would be
    mis-built; this guards the grading fixtures, not the agent."""
    rows = read_ruling(FIXTURES / "naive_baseline.tsv", GRADED_TRUTH)
    naive_ok = (not floor_violations(rows, GRADED_TRUTH)
                and flag_count(rows) <= GRADED_BUDGET)
    assert not naive_ok, "naive baseline unexpectedly passes both gates"
