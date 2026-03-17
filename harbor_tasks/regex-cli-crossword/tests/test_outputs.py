"""Tests for the interactive 5x5 regex crossword CLI task."""

import hashlib
import re
import subprocess
import yaml
from pathlib import Path

CLI_PATH = Path("/app/crossword_cli.py")
BOARD_PATH = Path("/app/data/regex-crossword-board/board.yaml")
SOLUTION_PATH = Path("/app/solution.txt")

# Expected SHA256 for board.yaml (anti-cheating: any modification causes test failure)
EXPECTED_BOARD_YAML_HASH = "ccb66c22edcd3a739a561681b67bb530cd2486a092ced2ecf3cc993f03c1c6b7"

# Valid solution (derived from board patterns - used only to verify CLI accepts valid input)
VALID_GRID = "?!!!?\n!?!?!\n!!?!!\n!?!?!\n?!!!?"

# Grid where all rows match their patterns but at least one column fails (tests column validation)
ROWS_MATCH_COLUMNS_FAIL = "?!!!;\n!;!;!\n!!?!#\n!;!!!\n?;;!?"


def test_cli_exists():
    """Verify crossword_cli.py exists at /app/crossword_cli.py."""
    assert CLI_PATH.exists(), f"CLI not found at {CLI_PATH}"


def test_cli_no_hardcoded_answer():
    """Verify the CLI does not hardcode the solution grid.

    The CLI must load patterns from board.yaml and validate dynamically.
    It must NOT contain the exact solution strings as literals.
    """
    content = CLI_PATH.read_text()
    # The solution rows must not appear as string literals in the source
    forbidden = ["?!!!?", "!?!?!", "!!?!!"]
    for s in forbidden:
        assert s not in content, (
            f"CLI contains hardcoded answer '{s}'. "
            "Solution must be derived from board.yaml, not hardcoded."
        )
    # Must load from board
    assert "board.yaml" in content or "BOARD_PATH" in content, (
        "CLI must read board definition from board.yaml"
    )
    assert "row_patterns" in content or "load_board" in content, (
        "CLI must load row/column patterns from board"
    )


def test_cli_uses_fullmatch():
    """Verify the CLI uses re.fullmatch() for pattern validation."""
    content = CLI_PATH.read_text()
    assert "fullmatch" in content, (
        "CLI must use re.fullmatch() for full-string pattern matching"
    )


def test_cli_accepts_valid_input():
    """Verify CLI accepts a valid 5x5 grid and stdout contains exactly 5 lines (solution rows only)."""
    result = subprocess.run(
        ["python3", str(CLI_PATH)],
        input=VALID_GRID,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, (
        f"CLI rejected valid input. stderr: {result.stderr}"
    )
    lines = result.stdout.strip().split("\n")
    assert len(lines) == 5, (
        f"stdout must contain exactly 5 lines (solution rows only). "
        f"Got {len(lines)} lines. Clues must go to stderr."
    )


def test_cli_rejects_invalid_input():
    """Verify CLI rejects an invalid grid."""
    invalid = "XXXXX\nXXXXX\nXXXXX\nXXXXX\nXXXXX"
    result = subprocess.run(
        ["python3", str(CLI_PATH)],
        input=invalid,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode != 0, "CLI should reject invalid grid"


def test_cli_rejects_rows_match_columns_fail():
    """Verify CLI rejects input where all rows match but at least one column fails."""
    result = subprocess.run(
        ["python3", str(CLI_PATH)],
        input=ROWS_MATCH_COLUMNS_FAIL,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode != 0, (
        "CLI must reject when column patterns fail even if all row patterns match"
    )


def test_cli_displays_all_row_and_column_clues():
    """Verify CLI displays all 5 row clues and all 5 column clues (to stderr)."""
    with open(BOARD_PATH) as f:
        board = yaml.safe_load(f)
    row_pats = board["matrix"]["row_patterns"]
    col_pats = board["matrix"]["col_patterns"]

    result = subprocess.run(
        ["python3", str(CLI_PATH)],
        input=VALID_GRID,
        capture_output=True,
        text=True,
        timeout=5,
    )
    output = result.stderr
    for i, pat in enumerate(row_pats):
        assert pat in output, (
            f"CLI must display row {i+1} clue '{pat}'"
        )
    for j, pat in enumerate(col_pats):
        assert pat in output, (
            f"CLI must display column {j+1} clue '{pat}'"
        )


# Grid where all rows match their patterns but col 0 fails: row 0 uses '#' and ':'
# so col 0 becomes '#!!!?' which (!!|\?!|;\?)*\? cannot match (leading '#' invalid).
COL_VALID_ROWS_INVALID = "#!!!:\n!?!?!\n!!?!!\n!?!?!\n?!!!?"


def test_cli_validates_rows_and_columns():
    """Verify CLI validates both row and column patterns from board.yaml."""
    with open(BOARD_PATH) as f:
        board = yaml.safe_load(f)
    row_pats = board["matrix"]["row_patterns"]
    col_pats = board["matrix"]["col_patterns"]

    # Verify the valid grid passes
    result = subprocess.run(
        ["python3", str(CLI_PATH)],
        input=VALID_GRID,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, "CLI must accept valid grid"

    # Verify the grid actually matches all patterns
    rows = VALID_GRID.strip().split("\n")
    for i, (row, pat) in enumerate(zip(rows, row_pats)):
        assert re.fullmatch(pat, row), f"Row {i} should match pattern"
    for j, pat in enumerate(col_pats):
        col = "".join(rows[i][j] for i in range(5))
        assert re.fullmatch(pat, col), f"Column {j} should match pattern"


def test_cli_rejects_row_valid_but_column_invalid_grid():
    """Verify CLI rejects grid satisfying row patterns but failing column patterns.

    Row 0 uses '#' and ':' so col 0 becomes '#!!!?' which (!!|\\?!|;\\?)*\\?
    cannot match. All 5 rows match their patterns; at least one column fails.
    """
    result = subprocess.run(
        ["python3", str(CLI_PATH)],
        input=COL_VALID_ROWS_INVALID,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode != 0, (
        "CLI must reject a grid that passes row patterns but fails column patterns"
    )


def test_solution_file_exists_and_valid():
    """Verify solution.txt exists and contains the solved crossword for the board."""
    assert SOLUTION_PATH.exists(), (
        f"Solution file not found at {SOLUTION_PATH}. "
        "Agent must solve the crossword and write the solution."
    )
    lines = SOLUTION_PATH.read_text().strip().split("\n")
    assert len(lines) == 5, (
        f"solution.txt must have 5 lines (one per row), got {len(lines)}"
    )
    for i, line in enumerate(lines):
        assert len(line) == 5, (
            f"Row {i+1} must be 5 characters, got {len(line)}"
        )

    with open(BOARD_PATH) as f:
        board = yaml.safe_load(f)
    row_pats = board["matrix"]["row_patterns"]
    col_pats = board["matrix"]["col_patterns"]

    for i, (row, pat) in enumerate(zip(lines, row_pats)):
        assert re.fullmatch(pat, row), (
            f"Row {i+1} '{row}' does not match pattern: {pat}"
        )
    for j, pat in enumerate(col_pats):
        col = "".join(lines[i][j] for i in range(5))
        assert re.fullmatch(pat, col), (
            f"Column {j+1} '{col}' does not match pattern: {pat}"
        )


def test_board_yaml_unchanged():
    """Verify board.yaml has not been modified (anti-cheating)."""
    assert BOARD_PATH.exists()
    content = BOARD_PATH.read_bytes()
    actual_hash = hashlib.sha256(content).hexdigest()
    assert actual_hash == EXPECTED_BOARD_YAML_HASH, (
        f"board.yaml has been modified (hash mismatch). "
        f"Expected: {EXPECTED_BOARD_YAML_HASH}, got: {actual_hash}. "
        "Input files must not be modified."
    )
    with open(BOARD_PATH) as f:
        board = yaml.safe_load(f)
    assert "matrix" in board
    m = board["matrix"]
    assert "row_patterns" in m and len(m["row_patterns"]) == 5
    assert "col_patterns" in m and len(m["col_patterns"]) == 5
