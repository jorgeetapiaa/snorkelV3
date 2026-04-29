"""Milestone 3 verification: patched coalesce.c passes the full test suite."""

import subprocess
from pathlib import Path

_APP = Path("/app")
DATA_DIR = _APP / "data"
COALESCE_PATH = DATA_DIR / "alloc" / "coalesce.c"
M2_TEST_PATH = DATA_DIR / "selftest" / "check_coalesce.c"


class TestMilestone3:
    """Milestone 3: patched coalesce.c passes the full suite."""

    def test_coalesce_c_was_modified(self) -> None:
        """The buggy '(intra >> 1)' expression has been removed."""
        text = COALESCE_PATH.read_text()
        assert "intra >> 1" not in text and "(intra>>1)" not in text, (
            "coalesce.c still contains the buggy '(intra >> 1)' expression"
        )

    def test_make_test_passes(self) -> None:
        """make test from /app/data exits 0 after the patch and includes check_coalesce."""
        assert M2_TEST_PATH.exists(), (
            "check_coalesce.c is missing -- make test only runs the basic suite, "
            "which is not enough to certify the milestone 3 fix"
        )
        subprocess.run(
            ["make", "clean"],
            cwd=str(DATA_DIR),
            capture_output=True,
            text=True,
            timeout=60,
        )
        result = subprocess.run(
            ["make", "test"],
            cwd=str(DATA_DIR),
            capture_output=True,
            text=True,
            timeout=180,
        )
        assert result.returncode == 0, (
            "make test exited non-zero after the milestone 3 patch. "
            f"stdout=\n{result.stdout[-1500:]}\nstderr=\n{result.stderr[-1500:]}"
        )
        assert (
            "check_coalesce" in result.stdout
            or (DATA_DIR / "build" / "check_coalesce").exists()
        ), (
            "make test ran but never built check_coalesce -- the M2 test was not picked up"
        )

    def test_existing_basic_suite_still_passes(self) -> None:
        """The original check_alloc suite still runs clean."""
        subprocess.run(
            ["make", "clean"],
            cwd=str(DATA_DIR),
            capture_output=True,
            text=True,
            timeout=60,
        )
        result = subprocess.run(
            ["make", "build/check_alloc"],
            cwd=str(DATA_DIR),
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert result.returncode == 0, (
            f"basic suite failed to build: {result.stderr[-500:]}"
        )
        run_res = subprocess.run(
            [str(DATA_DIR / "build" / "check_alloc")],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert run_res.returncode == 0, (
            "the existing check_alloc suite no longer passes after the patch. "
            f"output: {run_res.stderr[-1000:]}"
        )

    def test_m2_test_now_passes(self) -> None:
        """The agent's M2 check_coalesce.c also exits 0 after the fix."""
        assert M2_TEST_PATH.exists(), "M2 test file missing"
        subprocess.run(
            ["make", "clean"],
            cwd=str(DATA_DIR),
            capture_output=True,
            text=True,
            timeout=60,
        )
        result = subprocess.run(
            ["make", "build/check_coalesce"],
            cwd=str(DATA_DIR),
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert result.returncode == 0, (
            f"check_coalesce failed to build: {result.stderr[-500:]}"
        )
        run_res = subprocess.run(
            [str(DATA_DIR / "build" / "check_coalesce")],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert run_res.returncode == 0, (
            "the M2 fragmentation test still fails after the patch. "
            f"output: {run_res.stderr[-1000:]}"
        )
