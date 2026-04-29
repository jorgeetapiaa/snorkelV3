"""Milestone 2 verification: diagnosis.json + test_coalesce.c."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

_APP = Path("/app")
DATA_DIR = _APP / "data"
DIAG_PATH = _APP / "diagnosis.json"
TEST_PATH = DATA_DIR / "selftest" / "check_coalesce.c"
REQUIRED_KEYS = {"file", "function", "line", "formula_actual", "diverge_condition"}

BUGGY_COALESCE_C = """\
#include "coalesce.h"
#include "buddy.h"

int coalesce_up(const pool_tier_t* tier, int block_index, int level)
{
    int intra = block_index - tier->base;
    int parent_intra = (intra >> 1);
    return parent_intra + tier->base;
}
"""


def _load_diag():
    assert DIAG_PATH.exists(), f"{DIAG_PATH} not found"
    return json.loads(DIAG_PATH.read_text())


def _compile_against_buggy_coalesce(out_path: Path) -> subprocess.CompletedProcess:
    """Copy the codebase into a temp dir, replace coalesce.c with the
    known-buggy version, and compile the agent's harness file against it."""
    work = Path(tempfile.mkdtemp(prefix="m2_buggy_"))
    for sub in ("alloc", "ecs", "selftest"):
        shutil.copytree(DATA_DIR / sub, work / sub)
    (work / "alloc" / "coalesce.c").write_text(BUGGY_COALESCE_C)
    cmd = [
        "gcc",
        "-O2",
        "-Wall",
        "-std=c11",
        "-Ialloc",
        "-Iecs",
        "-Iselftest",
        "-o",
        str(out_path),
        "selftest/check_coalesce.c",
        "alloc/pool.c",
        "alloc/buddy.c",
        "alloc/coalesce.c",
        "alloc/tier.c",
        "ecs/entity.c",
        "ecs/world.c",
    ]
    return subprocess.run(
        cmd, cwd=str(work), capture_output=True, text=True, timeout=60
    )


class TestMilestone2:
    """Milestone 2: identify the bit-arithmetic mistake and ship a test."""

    def test_diagnosis_has_required_keys(self) -> None:
        """diagnosis.json contains the five required schema keys."""
        d = _load_diag()
        missing = REQUIRED_KEYS - set(d.keys())
        assert not missing, f"diagnosis.json missing keys {missing}"

    def test_file_points_to_coalesce(self) -> None:
        """The file field names the coalesce source unit."""
        d = _load_diag()
        assert "coalesce" in str(d["file"]).lower(), (
            f"file '{d['file']}' does not point to coalesce.c"
        )

    def test_function_is_coalesce_up(self) -> None:
        """The function field names the buggy function coalesce_up."""
        d = _load_diag()
        assert "coalesce_up" in str(d["function"]), (
            f"function '{d['function']}' is not coalesce_up"
        )

    def test_formula_actual_describes_shift(self) -> None:
        """formula_actual mentions the right-shift-by-one expression."""
        d = _load_diag()
        s = str(d["formula_actual"]).lower()
        assert ">> 1" in s or ">>1" in s or "shift" in s, (
            f"formula_actual '{d['formula_actual']}' does not describe a "
            f"right shift by one"
        )

    def test_diverge_condition_is_nonempty(self) -> None:
        """diverge_condition is a substantive description, not a stub."""
        d = _load_diag()
        s = str(d["diverge_condition"]).strip()
        assert len(s) >= 20, "diverge_condition too short to be useful"

    def test_test_coalesce_c_exists(self) -> None:
        """The agent has dropped check_coalesce.c beside the basic suite."""
        assert TEST_PATH.exists(), f"{TEST_PATH} not found"

    def test_test_coalesce_no_forbidden_calls(self) -> None:
        """The test does not shell out or peek at allocator source at runtime."""
        text = TEST_PATH.read_text()
        for forbidden in (
            "system(",
            "popen(",
            "fork(",
            "exec(",
            "fopen(",
            "freopen(",
            "open(",
            "openat(",
        ):
            assert forbidden not in text, (
                f"check_coalesce.c uses forbidden call '{forbidden}'"
            )

    def test_test_coalesce_compiles_against_buggy_allocator(self) -> None:
        """The submitted test compiles cleanly against the original code."""
        out = Path(tempfile.mktemp(prefix="m2_bin_"))
        result = _compile_against_buggy_coalesce(out)
        assert result.returncode == 0, (
            f"test_coalesce.c does not compile against the buggy allocator: "
            f"{result.stderr[-1000:]}"
        )
        assert out.exists()

    def test_test_coalesce_demonstrates_bug(self) -> None:
        """Run against the buggy allocator the test must exit non-zero."""
        out = Path(tempfile.mktemp(prefix="m2_demo_"))
        compile_res = _compile_against_buggy_coalesce(out)
        assert compile_res.returncode == 0
        run_res = subprocess.run([str(out)], capture_output=True, text=True, timeout=30)
        assert run_res.returncode != 0, (
            "test_coalesce.c exits 0 against the known-buggy allocator. "
            "The submitted test does not actually demonstrate the "
            "coalesce_up fragmentation/aliasing bug. "
            f"stdout={run_res.stdout[-300:]} stderr={run_res.stderr[-300:]}"
        )
