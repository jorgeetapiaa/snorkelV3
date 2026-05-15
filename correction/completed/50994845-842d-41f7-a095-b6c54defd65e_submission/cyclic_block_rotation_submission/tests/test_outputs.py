from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


CANARY_STRING = "TERMINUS_TASK_ROTATE_7d51b1c2"


def setup_input_files(input_dir: Path, test_cases: list[tuple[int, str, str]], filename: str) -> None:
    """Create an input file with the given test cases."""
    input_dir.mkdir(parents=True, exist_ok=True)
    input_file = input_dir / filename
    lines = [str(len(test_cases))]
    for n, s, t in test_cases:
        lines.append(str(n))
        lines.append(s)
        lines.append(t)
    input_file.write_text("\n".join(lines) + "\n")


def run_solver(input_dir: Path = Path("/app/input"), output_dir: Path = Path("/app/output")) -> subprocess.CompletedProcess:
    """Run /app/rotate_solver.py with the given input and output directories."""
    solver_path = Path("/app/rotate_solver.py")
    assert solver_path.exists(), f"Expected solver at {solver_path}, but it does not exist"

    proc = subprocess.run(
        [
            sys.executable,
            str(solver_path),
            "--input-dir",
            str(input_dir),
            "--output-dir",
            str(output_dir),
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    return proc


def run_solver_with_args(args: list[str]) -> subprocess.CompletedProcess:
    """Run /app/rotate_solver.py with explicit command-line arguments."""
    solver_path = Path("/app/rotate_solver.py")
    assert solver_path.exists(), f"Expected solver at {solver_path}, but it does not exist"
    return subprocess.run(
        [sys.executable, str(solver_path), *args],
        text=True,
        capture_output=True,
        check=False,
    )


def parse_output_file(output_file: Path) -> list[int]:
    """Parse an output file into a list of integers, one per non-empty line."""
    content = output_file.read_text()
    lines = [line for line in content.splitlines() if line.strip() != ""]
    values: list[int] = []
    for line in lines:
        # This will raise ValueError if the format is incorrect, which is fine for the test.
        values.append(int(line.strip()))
    return values


def clean_paths(*paths: Path) -> None:
    """Remove test input/output paths from previous runs."""
    for path in paths:
        if path.exists():
            shutil.rmtree(path)


def assert_integer_lines(output_file: Path, expected_count: int) -> None:
    """Verify an output file has exactly the expected integer-only lines."""
    content = output_file.read_text()
    assert content.endswith("\n"), f"{output_file} must end with a newline"
    lines = content.splitlines()
    assert len(lines) == expected_count, (
        f"Expected {expected_count} lines in {output_file}, got {len(lines)}"
    )
    for line in lines:
        assert line == str(int(line)), f"Invalid integer output line: {line!r}"


def test_output_directory_and_canary_present():
    """Verify that /app/output/ directory is created and /app/rotate_solver.py contains the canary string."""
    # Use a tiny input so that we don't depend on the solver's correctness here.
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    
    # Clean up from previous runs
    clean_paths(output_dir, input_dir)
    
    # Create input file
    setup_input_files(input_dir, [(1, "a", "a")], "test1.txt")
    
    # Run solver
    proc = run_solver(input_dir, output_dir)
    assert proc.returncode == 0, f"Solver failed with stderr: {proc.stderr}"
    
    # Verify output directory exists
    assert output_dir.exists(), "Expected /app/output/ directory to exist after running the solver"
    
    # Verify the canary string appears in the solver code (anti-cheating measure)
    solver_path = Path("/app/rotate_solver.py")
    solver_code = solver_path.read_text()
    assert CANARY_STRING in solver_code, (
        f"Canary string {CANARY_STRING!r} not found in /app/rotate_solver.py"
    )


def test_basic_correctness_small_cases():
    """Check correctness on a set of small, hand-verified cases."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    
    # Clean up from previous runs
    clean_paths(output_dir, input_dir)
    
    # Cases: (N, S, T, expected_answer)
    cases = [
        (1, "a", "a", 0),
        (2, "ab", "ab", 0),
        (2, "ab", "ba", 1),
        (3, "abc", "bca", 1),
        (3, "abc", "cab", 2),
        (4, "aabb", "abab", 1),
        (4, "aabb", "bbaa", 2),
        (4, "abcd", "dabc", 3),
    ]
    
    # Create input file (extract only n, s, t from cases which have (n, s, t, expected))
    test_data = [(n, s, t) for n, s, t, _ in cases]
    setup_input_files(input_dir, test_data, "small_cases.txt")
    
    # Run solver
    proc = run_solver(input_dir, output_dir)
    assert proc.returncode == 0, f"Solver failed with stderr: {proc.stderr}"
    
    # Check output file
    output_file = output_dir / "output_small_cases.txt"
    assert output_file.exists(), f"Expected output file {output_file} to exist"
    
    values = parse_output_file(output_file)
    assert len(values) == len(cases), f"Expected {len(cases)} lines of output, got {len(values)}"
    assert_integer_lines(output_file, len(cases))

    expected = [exp for (_, _, _, exp) in cases]
    assert values == expected, f"Expected {expected}, got {values}"


def test_larger_and_repeated_cases():
    """Validate behavior on more complex cases, including repeated characters and 3+ operations."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    
    # Clean up from previous runs
    clean_paths(output_dir, input_dir)
    
    cases = [
        (5, "abcde", "bcdea", 1),
        (6, "abcdef", "bcdefa", 1),
        (7, "abcdefg", "bcdefga", 1),
        (6, "aabbcc", "baccab", 3),
        (6, "abcabc", "cabcab", 2),
        (6, "aabbaa", "baaaba", 3),
    ]
    
    # Create input file (extract only n, s, t from cases which have (n, s, t, expected))
    test_data = [(n, s, t) for n, s, t, _ in cases]
    setup_input_files(input_dir, test_data, "large_cases.txt")
    
    # Run solver
    proc = run_solver(input_dir, output_dir)
    assert proc.returncode == 0, f"Solver failed with stderr: {proc.stderr}"
    
    # Check output file
    output_file = output_dir / "output_large_cases.txt"
    assert output_file.exists(), f"Expected output file {output_file} to exist"
    
    values = parse_output_file(output_file)
    assert len(values) == len(cases), f"Expected {len(cases)} lines of output, got {len(values)}"
    assert_integer_lines(output_file, len(cases))

    expected = [exp for (_, _, _, exp) in cases]
    assert values == expected, f"Expected {expected}, got {values}"


def test_impossible_cases_are_reported():
    """Check that non-anagram transformations return -1 and update summary counts."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    clean_paths(output_dir, input_dir)

    cases = [
        (3, "abc", "abd", -1),
        (4, "aabb", "abcc", -1),
        (2, "ab", "ba", 1),
    ]
    setup_input_files(input_dir, [(n, s, t) for n, s, t, _ in cases], "mixed.txt")

    proc = run_solver(input_dir, output_dir)
    assert proc.returncode == 0, f"Solver failed with stderr: {proc.stderr}"

    output_file = output_dir / "output_mixed.txt"
    values = parse_output_file(output_file)
    assert values == [exp for (_, _, _, exp) in cases]

    summary_lines = (output_dir / "summary.txt").read_text().strip().splitlines()
    assert summary_lines == ["1", "3", "2"]


def test_summary_file_created():
    """Verify that summary.txt is created with correct statistics."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    
    # Clean up from previous runs
    clean_paths(output_dir, input_dir)
    
    # Create two input files
    setup_input_files(input_dir, [(2, "ab", "ba"), (3, "abc", "cab")], "file1.txt")
    setup_input_files(input_dir, [(1, "a", "a")], "file2.txt")
    
    # Run solver
    proc = run_solver(input_dir, output_dir)
    assert proc.returncode == 0, f"Solver failed with stderr: {proc.stderr}"
    
    # Check summary file
    summary_file = output_dir / "summary.txt"
    assert summary_file.exists(), f"Expected summary file {summary_file} to exist"
    
    summary_lines = summary_file.read_text().strip().splitlines()
    assert len(summary_lines) >= 3, f"Expected at least 3 lines in summary, got {len(summary_lines)}"
    
    num_files = int(summary_lines[0])
    num_cases = int(summary_lines[1])
    num_impossible = int(summary_lines[2])
    
    assert num_files == 2, f"Expected 2 input files processed, got {num_files}"
    assert num_cases == 3, f"Expected 3 test cases processed, got {num_cases}"
    assert num_impossible == 0, f"Expected 0 impossible cases, got {num_impossible}"


def test_default_cli_paths_are_used():
    """Running without arguments should use /app/input and /app/output."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    clean_paths(output_dir, input_dir)

    setup_input_files(input_dir, [(2, "ab", "ba")], "defaults.txt")
    proc = run_solver_with_args([])
    assert proc.returncode == 0, f"Solver failed with stderr: {proc.stderr}"
    assert parse_output_file(output_dir / "output_defaults.txt") == [1]


def test_missing_input_directory_errors():
    """Missing input directory should print to stderr and exit with code 1."""
    missing_input = Path("/app/does_not_exist_input")
    output_dir = Path("/app/output")
    clean_paths(output_dir)
    if missing_input.exists():
        shutil.rmtree(missing_input)

    proc = run_solver(missing_input, output_dir)
    assert proc.returncode == 1
    assert proc.stderr.strip(), "Expected an error message on stderr"


def test_malformed_input_file_is_skipped():
    """Malformed input files should be skipped while other files are processed."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    clean_paths(output_dir, input_dir)

    setup_input_files(input_dir, [(2, "ab", "ba")], "valid.txt")
    (input_dir / "bad.txt").write_text("2\n3\nabc\n", encoding="utf-8")

    proc = run_solver(input_dir, output_dir)
    assert proc.returncode == 0, f"Solver failed with stderr: {proc.stderr}"
    assert (output_dir / "output_valid.txt").exists()
    assert not (output_dir / "output_bad.txt").exists()
    assert (output_dir / "summary.txt").read_text().strip().splitlines() == ["1", "1", "0"]


def test_multiple_runs_are_deterministic():
    """Running twice on the same inputs should produce identical output files."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    clean_paths(output_dir, input_dir)

    setup_input_files(input_dir, [(4, "abcd", "dabc"), (4, "aabb", "abab")], "repeat.txt")

    first = run_solver(input_dir, output_dir)
    assert first.returncode == 0, f"Solver failed with stderr: {first.stderr}"
    first_outputs = {path.name: path.read_text() for path in sorted(output_dir.glob("*.txt"))}

    second = run_solver(input_dir, output_dir)
    assert second.returncode == 0, f"Solver failed with stderr: {second.stderr}"
    second_outputs = {path.name: path.read_text() for path in sorted(output_dir.glob("*.txt"))}

    assert second_outputs == first_outputs

