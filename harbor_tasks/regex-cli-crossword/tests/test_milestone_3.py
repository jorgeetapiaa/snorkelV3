"""Tests for milestone 3: Solve Puzzle 2."""

import hashlib
import re
import subprocess
import yaml

from conftest import BOARD2_PATH, CLI_PATH, EXPECTED_BOARD2_YAML_HASH, SOLUTION2_PATH


def test_solution2_file_exists_and_valid():
    """Verify solution2.txt exists and contains the solved crossword for board2."""
    assert SOLUTION2_PATH.exists(), (
        f"Solution file not found at {SOLUTION2_PATH}. "
        "Agent must solve puzzle 2 and write the solution."
    )
    lines = SOLUTION2_PATH.read_text().strip().split("\n")
    assert len(lines) == 5, (
        f"solution2.txt must have 5 lines (one per row), got {len(lines)}"
    )
    for i, line in enumerate(lines):
        assert len(line) == 5, (
            f"Row {i+1} must be 5 characters, got {len(line)}"
        )

    with open(BOARD2_PATH) as f:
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


def test_solution2_validated_by_cli():
    """Verify the solution in solution2.txt is accepted by the CLI when run with board2.yaml."""
    assert SOLUTION2_PATH.exists(), "solution2.txt must exist for CLI validation"
    assert CLI_PATH.exists(), "CLI must exist (Milestone 1) to validate solution"

    solution_content = SOLUTION2_PATH.read_text().strip()
    result = subprocess.run(
        ["python3", str(CLI_PATH), str(BOARD2_PATH)],
        input=solution_content,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, (
        f"CLI must accept the puzzle 2 solution. stderr: {result.stderr}"
    )
    stdout_lines = result.stdout.strip().split("\n")
    assert len(stdout_lines) == 5, (
        f"CLI stdout must contain exactly 5 lines, got {len(stdout_lines)}"
    )
    expected_lines = solution_content.split("\n")
    assert stdout_lines == expected_lines, (
        "CLI stdout must match the solution2 file content"
    )


def test_board2_yaml_unchanged():
    """Verify board2.yaml has not been modified (anti-cheating)."""
    assert BOARD2_PATH.exists()
    content = BOARD2_PATH.read_bytes()
    actual_hash = hashlib.sha256(content).hexdigest()
    assert actual_hash == EXPECTED_BOARD2_YAML_HASH, (
        f"board2.yaml has been modified (hash mismatch). "
        f"Expected: {EXPECTED_BOARD2_YAML_HASH}, got: {actual_hash}. "
        "Input files must not be modified."
    )
    with open(BOARD2_PATH) as f:
        board = yaml.safe_load(f)
    assert "matrix" in board
    m = board["matrix"]
    assert "row_patterns" in m and len(m["row_patterns"]) == 5
    assert "col_patterns" in m and len(m["col_patterns"]) == 5
