"""Tests for milestone 2: Solve the crossword."""

import re
import subprocess
import yaml

from conftest import BOARD_PATH, CLI_PATH, SOLUTION_PATH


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


def test_solution_validated_by_cli():
    """Verify the solution in solution.txt is accepted by the CLI (ensures M2 depends on M1)."""
    assert SOLUTION_PATH.exists(), "solution.txt must exist for CLI validation"
    assert CLI_PATH.exists(), "CLI must exist (Milestone 1) to validate solution"

    solution_content = SOLUTION_PATH.read_text().strip()
    result = subprocess.run(
        ["python3", str(CLI_PATH)],
        input=solution_content,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, (
        f"CLI must accept the solution. stderr: {result.stderr}"
    )
    stdout_lines = result.stdout.strip().split("\n")
    assert len(stdout_lines) == 5, (
        f"CLI stdout must contain exactly 5 lines, got {len(stdout_lines)}"
    )
    expected_lines = solution_content.split("\n")
    assert stdout_lines == expected_lines, (
        "CLI stdout must match the solution file content"
    )
