import subprocess
import re
from pathlib import Path


# ---------------------------------------------------------------------------
# Test binary exists and runs
# ---------------------------------------------------------------------------

def test_run_tests_binary_exists():
    """The compiled unit-test binary must exist at /app/tests/run_tests."""
    assert Path("/app/tests/run_tests").exists(), "/app/tests/run_tests binary not found"


def test_run_tests_binary_is_executable():
    """The /app/tests/run_tests binary must have execute permission."""
    p = Path("/app/tests/run_tests")
    assert p.exists() and (p.stat().st_mode & 0o111), "/app/tests/run_tests is not executable"


def test_test_source_exists():
    """The unit-test source file must exist at /app/tests/test_books.cpp."""
    assert Path("/app/tests/test_books.cpp").exists(), "/app/tests/test_books.cpp not found"


# ---------------------------------------------------------------------------
# Unit test execution
# ---------------------------------------------------------------------------

def test_run_tests_exits_zero():
    """Running /app/tests/run_tests must exit with status 0."""
    result = subprocess.run(["/app/tests/run_tests"], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, \
        f"run_tests exited {result.returncode}\nstdout: {result.stdout}\nstderr: {result.stderr}"


def test_run_tests_prints_summary_line():
    """Running /app/tests/run_tests must print a line matching 'X tests passed'."""
    result = subprocess.run(["/app/tests/run_tests"], capture_output=True, text=True, timeout=30)
    combined = result.stdout + result.stderr
    assert re.search(r"\d+ tests passed", combined), \
        f"Output does not contain 'X tests passed' pattern.\nOutput: {combined}"


def test_run_tests_at_least_8_tests_passed():
    """The summary line must report at least 8 tests passed."""
    result = subprocess.run(["/app/tests/run_tests"], capture_output=True, text=True, timeout=30)
    combined = result.stdout + result.stderr
    m = re.search(r"(\d+) tests passed", combined)
    assert m is not None, f"Could not find 'X tests passed' in output: {combined}"
    count = int(m.group(1))
    assert count >= 8, f"Expected at least 8 tests passed, got {count}"


def test_run_tests_covers_book_creation():
    """test_books.cpp output must reference a book-creation test case by name."""
    result = subprocess.run(["/app/tests/run_tests"], capture_output=True, text=True, timeout=30)
    combined = result.stdout + result.stderr
    assert "auto_increment" in combined or "create" in combined.lower(), \
        f"Output should reference a book-creation test (e.g. 'auto_increment' or 'create').\nOutput: {combined}"


# ---------------------------------------------------------------------------
# Source code checks
# ---------------------------------------------------------------------------

def test_source_tests_empty_store():
    """test_books.cpp must verify that a new store contains no books."""
    src = Path("/app/tests/test_books.cpp").read_text()
    assert "empty" in src.lower() or "is_empty" in src or "size()" in src or "books.empty" in src, \
        "test_books.cpp must test that the store is empty on initialization"


def test_source_tests_genre_filter():
    """test_books.cpp must exercise genre-based filtering."""
    src = Path("/app/tests/test_books.cpp").read_text()
    assert "genre" in src.lower(), "test_books.cpp must test genre filtering"


def test_source_tests_delete():
    """test_books.cpp must exercise the book-deletion path."""
    src = Path("/app/tests/test_books.cpp").read_text()
    assert "remove" in src or "delete" in src.lower() or "erase" in src, \
        "test_books.cpp must test deletion"


def test_source_no_hardcoded_http():
    """test_books.cpp must be a pure unit test with no HTTP calls."""
    src = Path("/app/tests/test_books.cpp").read_text()
    assert "localhost" not in src and "8080" not in src, \
        "test_books.cpp must be a standalone unit test, not an HTTP client test"


def test_source_tests_update():
    """test_books.cpp must exercise the book-update path."""
    src = Path("/app/tests/test_books.cpp").read_text()
    assert "update" in src.lower(), \
        "test_books.cpp must include a test for updating a book"


def test_source_tests_nonexistent_id():
    """test_books.cpp must verify that fetching a nonexistent id returns nothing."""
    src = Path("/app/tests/test_books.cpp").read_text()
    assert "999" in src or "nonexistent" in src.lower() or "nullopt" in src or "has_value" in src, \
        "test_books.cpp must test fetching a nonexistent book id"
