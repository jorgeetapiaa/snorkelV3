from __future__ import annotations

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


def parse_output_file(output_file: Path) -> list[int]:
    """Parse an output file into a list of integers, one per non-empty line."""
    content = output_file.read_text()
    lines = [line for line in content.splitlines() if line.strip() != ""]
    values: list[int] = []
    for line in lines:
        # This will raise ValueError if the format is incorrect, which is fine for the test.
        values.append(int(line.strip()))
    return values


def test_output_directory_and_canary_present():
    """Verify that /app/output/ directory is created and /app/rotate_solver.py contains the canary string."""
    # Use a tiny input so that we don't depend on the solver's correctness here.
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    
    # Clean up from previous runs
    if output_dir.exists():
        import shutil
        shutil.rmtree(output_dir)
    if input_dir.exists():
        import shutil
        shutil.rmtree(input_dir)
    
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
    if output_dir.exists():
        import shutil
        shutil.rmtree(output_dir)
    if input_dir.exists():
        import shutil
        shutil.rmtree(input_dir)
    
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

    expected = [exp for (_, _, _, exp) in cases]
    assert values == expected, f"Expected {expected}, got {values}"


def test_larger_and_repeated_cases():
    """Validate behavior on more complex cases, including repeated characters and 3+ operations."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    
    # Clean up from previous runs
    if output_dir.exists():
        import shutil
        shutil.rmtree(output_dir)
    if input_dir.exists():
        import shutil
        shutil.rmtree(input_dir)
    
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

    expected = [exp for (_, _, _, exp) in cases]
    assert values == expected, f"Expected {expected}, got {values}"


def test_summary_file_created():
    """Verify that summary.txt is created with correct statistics."""
    input_dir = Path("/app/input")
    output_dir = Path("/app/output")
    
    # Clean up from previous runs
    if output_dir.exists():
        import shutil
        shutil.rmtree(output_dir)
    if input_dir.exists():
        import shutil
        shutil.rmtree(input_dir)
    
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

