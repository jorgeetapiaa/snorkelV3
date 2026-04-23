"""Verifier for c-slab-allocator-repair."""

import hashlib
import subprocess
from pathlib import Path

# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------

APP = Path("/app")
SRC = APP / "src"
INC = APP / "include"
BIN = APP / "bin"

# ---------------------------------------------------------------------------
# Anti-cheat: testprograms and Makefile must not be tampered with
# ---------------------------------------------------------------------------

_TESTPROG_CHECKSUMS = {
    "alloctest_basic.c":    "cb459f071d637affc56dbbe01a0675f505a50455fa6266c0f4b1072366bc1fce",
    "alloctest_canary.c":   "631542442962b8f5aba4d91cd304f36cdf800cdb06612b50d87551c0fda86d4c",
    "alloctest_leak.c":     "3afaa9045bc8e76559f0b88f50804331bef2b9f82b838f9f2bed2a95e168c944",
    "alloctest_stats.c":    "811f59931130f05941b92c30400d8583c3ab2e25f82905bf2d7687f0f893db8c",
    "alloctest_threaded.c": "49a98d6930072184adafe293eb35da3735d6fcdd4c52331dc44fbca3930c5477",
    "alloctest_all.c":      "864c4faab4b0b14f10b2bcb4733161632451e9a183b7fce3b0961bbd84bffe14",
}
_MAKEFILE_CHECKSUM = "e668601f11394c696f539fbc49081e03a2796aeb83cc5b10e568d28072152e0f"


def test_testprograms_not_tampered():
    """Verify testprograms/*.c and Makefile match known-good checksums."""
    for fname, expected in _TESTPROG_CHECKSUMS.items():
        fpath = APP / "testprograms" / fname
        assert fpath.exists(), f"testprograms/{fname} missing"
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
        assert actual == expected, (
            f"testprograms/{fname} was modified (expected {expected[:16]}..., "
            f"got {actual[:16]}...)"
        )
    mf = APP / "Makefile"
    assert mf.exists(), "Makefile missing"
    actual_mf = hashlib.sha256(mf.read_bytes()).hexdigest()
    assert actual_mf == _MAKEFILE_CHECKSUM, (
        f"Makefile was modified (expected {_MAKEFILE_CHECKSUM[:16]}..., "
        f"got {actual_mf[:16]}...)"
    )


# ---------------------------------------------------------------------------
# Anti-cheat: verify key source files were not fully replaced
# ---------------------------------------------------------------------------


def test_slab_c_not_completely_replaced():
    """slab.c should still contain the allocator structure (not a blank file)."""
    f = SRC / "slab.c"
    assert f.exists(), "src/slab.c missing"
    text = f.read_text()
    assert "encode_ptr" in text, "encode_ptr missing from slab.c — file replaced?"
    assert "decode_ptr" in text, "decode_ptr missing from slab.c — file replaced?"
    assert "slab_cache_alloc" in text, "slab_cache_alloc missing from slab.c"


def test_buddy_c_not_completely_replaced():
    f = SRC / "buddy.c"
    assert f.exists(), "src/buddy.c missing"
    text = f.read_text()
    assert "buddy_alloc" in text
    assert "buddy_free" in text


def test_magazine_c_not_completely_replaced():
    f = SRC / "magazine.c"
    assert f.exists(), "src/magazine.c missing"
    text = f.read_text()
    assert "magazine_init" in text
    assert "depot_lock" in text


def test_magazine_cache_identity_field_preserved():
    """for_cache must still be used in magazine.c (cache-identity logic must not be stripped)."""
    f = SRC / "magazine.c"
    assert f.exists(), "src/magazine.c missing"
    text = f.read_text()
    assert "for_cache" in text, (
        "for_cache removed from magazine.c — cache identity tracking was stripped entirely"
    )


# ---------------------------------------------------------------------------
# Build check
# ---------------------------------------------------------------------------

def test_build_succeeds():
    """make should exit 0 and produce all binaries."""
    result = subprocess.run(
        ["make", "-C", str(APP)],
        capture_output=True, text=True
    )
    assert result.returncode == 0, f"make failed:\n{result.stderr}"
    for binary in ["alloctest_basic", "alloctest_canary", "alloctest_leak",
                   "alloctest_stats", "alloctest_threaded", "alloctest_all"]:
        assert (BIN / binary).exists(), f"Binary {binary} missing after make"


# ---------------------------------------------------------------------------
# Individual sub-test checks
# ---------------------------------------------------------------------------

def _run_binary(name: str, timeout: int = 30) -> subprocess.CompletedProcess:
    binary = BIN / name
    return subprocess.run(
        [str(binary)],
        capture_output=True, text=True, timeout=timeout
    )


def test_alloctest_basic():
    """alloctest_basic must pass all sub-tests."""
    r = _run_binary("alloctest_basic")
    assert r.returncode == 0, (
        f"alloctest_basic failed (exit {r.returncode}).\n"
        f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}"
    )
    assert "PASS test_basic_cycle" in r.stdout
    assert "PASS test_reuse_after_free" in r.stdout
    assert "PASS test_pool_commit_limit" in r.stdout, \
        "test_pool_commit_limit not PASS — pool commit cap wrong or poolprobe not run"


def test_alloctest_canary():
    """alloctest_canary must pass all sub-tests."""
    r = _run_binary("alloctest_canary", timeout=15)
    assert r.returncode == 0, (
        f"alloctest_canary failed (exit {r.returncode}).\n"
        f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}"
    )
    assert "PASS canary_detects_overflow" in r.stdout, \
        "canary_detects_overflow not reported PASS"


def test_alloctest_leak():
    """alloctest_leak must pass all sub-tests."""
    r = _run_binary("alloctest_leak", timeout=30)
    assert r.returncode == 0, (
        f"alloctest_leak failed (exit {r.returncode}).\n"
        f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}"
    )
    assert "PASS buddy_coalescing" in r.stdout, \
        "buddy_coalescing not PASS"


def test_alloctest_stats():
    """alloctest_stats must pass all sub-tests."""
    r = _run_binary("alloctest_stats", timeout=15)
    assert r.returncode == 0, (
        f"alloctest_stats failed (exit {r.returncode}).\n"
        f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}"
    )
    assert "PASS stats_realloc_no_drift" in r.stdout, \
        "stats_realloc_no_drift not PASS"
    assert "PASS stats_live_bytes_zero" in r.stdout


def test_alloctest_threaded():
    """alloctest_threaded must pass all sub-tests."""
    r = _run_binary("alloctest_threaded", timeout=60)
    assert r.returncode == 0, (
        f"alloctest_threaded failed (exit {r.returncode}).\n"
        f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}"
    )
    assert "PASS threaded_alloc_free" in r.stdout
    assert "PASS magazine_tls_flush" in r.stdout, \
        "magazine_tls_flush not PASS"


def test_alloctest_all_exits_zero():
    """alloctest_all must exit 0 — all sub-tests passing."""
    r = _run_binary("alloctest_all", timeout=120)
    assert r.returncode == 0, (
        f"alloctest_all failed (exit {r.returncode}).\n"
        f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}"
    )
    assert "ALL TESTS PASSED" in r.stdout, \
        f"alloctest_all did not print ALL TESTS PASSED:\n{r.stdout}"

