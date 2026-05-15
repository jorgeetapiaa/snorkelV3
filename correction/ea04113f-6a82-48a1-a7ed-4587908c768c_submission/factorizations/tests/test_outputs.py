"""tests for kronecker-free matrix equation solver.

verifies the cli tool solves A @ X @ B = C correctly using factorization-based
methods without forming the explicit kronecker product.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SOLVER_SCRIPT = Path("/app/solver.py")
OUTPUT_DIR = Path("/app/output")
INPUT_DIR = Path("/app")


def run_solver(*args: str) -> subprocess.CompletedProcess:
    """run the solver script with given arguments."""
    cmd = [sys.executable, str(SOLVER_SCRIPT)] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def load_input_matrices() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """load A, B, C matrices from input directory."""
    A = np.load(INPUT_DIR / "A.npy")
    B = np.load(INPUT_DIR / "B.npy")
    C = np.load(INPUT_DIR / "C.npy")
    return A, B, C


def compute_relative_residual(
    A: np.ndarray, X: np.ndarray, B: np.ndarray, C: np.ndarray
) -> float:
    """compute ||A @ X @ B - C||_F / ||C||_F."""
    residual = A @ X @ B - C
    return np.linalg.norm(residual, "fro") / np.linalg.norm(C, "fro")


def compute_numerical_rank(M: np.ndarray, tol: float = 1e-10) -> int:
    """compute numerical rank using singular value threshold."""
    s = np.linalg.svd(M, compute_uv=False)
    threshold = tol * s[0] if len(s) > 0 else 0
    return int(np.sum(s > threshold))


def test_solver_script_exists():
    """verify that /app/solver.py exists."""
    assert SOLVER_SCRIPT.exists(), f"solver script not found at {SOLVER_SCRIPT}"


def test_missing_input_file_exits_code_1(tmp_path: Path):
    """verify solver exits with code 1 and prints error when input file is missing."""
    a_path = INPUT_DIR / "A.npy"
    a_backup = INPUT_DIR / "A.npy.backup"

    try:
        a_path.rename(a_backup)
        result = run_solver("solve")
        assert result.returncode == 1, "should exit with code 1 for missing input"
        assert "error: missing input file" in result.stderr.lower(), (
            f"should print missing file error to stderr, got: {result.stderr}"
        )
    finally:
        if a_backup.exists():
            a_backup.rename(a_path)


def test_solve_creates_output_directory():
    """verify that solve command creates /app/output/ if it doesn't exist."""
    import shutil

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)

    result = run_solver("solve")
    assert result.returncode == 0, f"solve command failed: {result.stderr}"
    assert OUTPUT_DIR.exists(), "output directory should be created"


def test_solve_creates_x_npy():
    """verify that solve command creates /app/output/X.npy."""
    result = run_solver("solve")
    assert result.returncode == 0, f"solve command failed: {result.stderr}"

    x_path = OUTPUT_DIR / "X.npy"
    assert x_path.exists(), f"X.npy not created at {x_path}"


def test_solve_creates_metrics_json():
    """verify that solve command creates /app/output/metrics.json."""
    result = run_solver("solve")
    assert result.returncode == 0, f"solve command failed: {result.stderr}"

    metrics_path = OUTPUT_DIR / "metrics.json"
    assert metrics_path.exists(), f"metrics.json not created at {metrics_path}"


def test_solution_shape_correct():
    """verify that X has shape n×p where A is m×n and B is p×q."""
    run_solver("solve")

    A, B, C = load_input_matrices()
    X = np.load(OUTPUT_DIR / "X.npy")

    expected_shape = (A.shape[1], B.shape[0])
    assert X.shape == expected_shape, (
        f"X shape {X.shape} doesn't match expected {expected_shape}"
    )


def test_solution_dtype_float64():
    """verify that X contains float64 values."""
    run_solver("solve")

    X = np.load(OUTPUT_DIR / "X.npy")
    assert X.dtype == np.float64, f"X dtype should be float64, got {X.dtype}"


def test_metrics_json_has_all_required_fields():
    """verify metrics.json contains all required fields."""
    run_solver("solve")

    metrics_path = OUTPUT_DIR / "metrics.json"
    metrics = json.loads(metrics_path.read_text())

    required_fields = [
        "relative_residual",
        "condition_A",
        "condition_B",
        "effective_condition",
        "regularization",
        "method",
        "solution_shape",
        "solution_norm",
        "residual_history",
        "numerical_rank_A",
        "numerical_rank_B",
    ]
    for field in required_fields:
        assert field in metrics, f"metrics missing required field: {field}"


def test_metrics_relative_residual_is_float():
    """verify relative_residual in metrics is a float value."""
    run_solver("solve")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert isinstance(metrics["relative_residual"], float), (
        "relative_residual should be a float"
    )


def test_metrics_condition_numbers_are_floats():
    """verify condition_A and condition_B in metrics are float values."""
    run_solver("solve")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert isinstance(metrics["condition_A"], float), "condition_A should be a float"
    assert isinstance(metrics["condition_B"], float), "condition_B should be a float"


def test_metrics_effective_condition_is_product():
    """verify effective_condition equals condition_A times condition_B."""
    run_solver("solve")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    expected = metrics["condition_A"] * metrics["condition_B"]
    actual = metrics["effective_condition"]

    rel_error = abs(actual - expected) / expected
    assert rel_error < 1e-10, (
        f"effective_condition {actual} should equal condition_A * condition_B = {expected}"
    )


def test_metrics_regularization_null_without_flag():
    """verify regularization is null when --regularization flag not provided."""
    run_solver("solve")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert metrics["regularization"] is None, (
        "regularization should be null without --regularization flag"
    )


def test_metrics_method_default_is_svd():
    """verify default method is svd when --method not specified."""
    run_solver("solve")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert metrics["method"] == "svd", f"default method should be svd, got {metrics['method']}"


def test_metrics_solution_shape_matches_x():
    """verify solution_shape in metrics matches actual X dimensions."""
    run_solver("solve")

    X = np.load(OUTPUT_DIR / "X.npy")
    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())

    expected = list(X.shape)
    assert metrics["solution_shape"] == expected, (
        f"solution_shape {metrics['solution_shape']} doesn't match X.shape {expected}"
    )


def test_metrics_solution_norm_correct():
    """verify solution_norm matches frobenius norm of X."""
    run_solver("solve")

    X = np.load(OUTPUT_DIR / "X.npy")
    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())

    expected_norm = np.linalg.norm(X, "fro")
    actual_norm = metrics["solution_norm"]

    rel_error = abs(actual_norm - expected_norm) / expected_norm
    assert rel_error < 1e-10, (
        f"solution_norm {actual_norm} doesn't match computed norm {expected_norm}"
    )


def test_metrics_residual_history_null_without_refine():
    """verify residual_history is null when --refine not provided."""
    run_solver("solve")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert metrics["residual_history"] is None, (
        "residual_history should be null without --refine flag"
    )


def test_metrics_numerical_rank_a_correct():
    """verify numerical_rank_A matches computed numerical rank."""
    run_solver("solve")

    A = np.load(INPUT_DIR / "A.npy")
    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())

    expected_rank = compute_numerical_rank(A)
    actual_rank = metrics["numerical_rank_A"]

    assert actual_rank == expected_rank, (
        f"numerical_rank_A {actual_rank} doesn't match expected {expected_rank}"
    )


def test_metrics_numerical_rank_b_correct():
    """verify numerical_rank_B matches computed numerical rank."""
    run_solver("solve")

    B = np.load(INPUT_DIR / "B.npy")
    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())

    expected_rank = compute_numerical_rank(B)
    actual_rank = metrics["numerical_rank_B"]

    assert actual_rank == expected_rank, (
        f"numerical_rank_B {actual_rank} doesn't match expected {expected_rank}"
    )


def test_condition_a_accuracy():
    """verify condition_A matches numpy's condition number calculation."""
    run_solver("solve")

    A = np.load(INPUT_DIR / "A.npy")
    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())

    expected_cond = np.linalg.cond(A)
    actual_cond = metrics["condition_A"]

    rel_error = abs(actual_cond - expected_cond) / expected_cond
    assert rel_error < 1e-6, (
        f"condition_A {actual_cond} doesn't match expected {expected_cond}"
    )


def test_condition_b_accuracy():
    """verify condition_B matches numpy's condition number calculation."""
    run_solver("solve")

    B = np.load(INPUT_DIR / "B.npy")
    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())

    expected_cond = np.linalg.cond(B)
    actual_cond = metrics["condition_B"]

    rel_error = abs(actual_cond - expected_cond) / expected_cond
    assert rel_error < 1e-6, (
        f"condition_B {actual_cond} doesn't match expected {expected_cond}"
    )


def test_relative_residual_below_threshold():
    """verify relative residual is ≤ 1e-8 for well-conditioned problem."""
    run_solver("solve")

    A, B, C = load_input_matrices()
    X = np.load(OUTPUT_DIR / "X.npy")

    rel_residual = compute_relative_residual(A, X, B, C)
    assert rel_residual <= 1e-8, (
        f"relative residual {rel_residual:.2e} exceeds threshold 1e-8"
    )


def test_metrics_residual_matches_actual():
    """verify relative_residual in metrics matches independently computed value."""
    run_solver("solve")

    A, B, C = load_input_matrices()
    X = np.load(OUTPUT_DIR / "X.npy")
    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())

    actual_residual = compute_relative_residual(A, X, B, C)
    reported_residual = metrics["relative_residual"]

    rel_error = abs(actual_residual - reported_residual) / max(actual_residual, 1e-15)
    assert rel_error < 1e-6, (
        f"reported residual {reported_residual:.2e} doesn't match "
        f"actual {actual_residual:.2e}"
    )


def test_method_svd_flag_accepted():
    """verify --method svd flag is accepted."""
    result = run_solver("solve", "--method", "svd")
    assert result.returncode == 0, f"solve with --method svd failed: {result.stderr}"

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert metrics["method"] == "svd", f"method should be svd, got {metrics['method']}"


def test_method_qr_flag_accepted():
    """verify --method qr flag is accepted and recorded."""
    result = run_solver("solve", "--method", "qr")
    assert result.returncode == 0, f"solve with --method qr failed: {result.stderr}"

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert metrics["method"] == "qr", f"method should be qr, got {metrics['method']}"


def test_method_qr_achieves_accuracy():
    """verify qr method achieves relative residual ≤ 1e-8."""
    run_solver("solve", "--method", "qr")

    A, B, C = load_input_matrices()
    X = np.load(OUTPUT_DIR / "X.npy")

    rel_residual = compute_relative_residual(A, X, B, C)
    assert rel_residual <= 1e-8, (
        f"qr method residual {rel_residual:.2e} exceeds threshold 1e-8"
    )


def test_regularization_flag_accepted():
    """verify --regularization flag is accepted with a positive float value."""
    result = run_solver("solve", "--regularization", "0.01")
    assert result.returncode == 0, (
        f"solve with --regularization failed: {result.stderr}"
    )


def test_regularization_stored_in_metrics():
    """verify regularization value is stored in metrics when flag is provided."""
    run_solver("solve", "--regularization", "0.01")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert metrics["regularization"] == 0.01, (
        f"regularization should be 0.01, got {metrics['regularization']}"
    )


def test_regularization_changes_solution():
    """verify that regularization produces a different solution than unregularized."""
    run_solver("solve")
    X_unreg = np.load(OUTPUT_DIR / "X.npy").copy()

    run_solver("solve", "--regularization", "1.0")
    X_reg = np.load(OUTPUT_DIR / "X.npy")

    diff = np.linalg.norm(X_unreg - X_reg, "fro")
    assert diff > 1e-10, "regularization should change the solution"


def test_regularization_reduces_solution_norm():
    """verify that tikhonov regularization reduces the frobenius norm of the solution."""
    run_solver("solve")
    X_unreg = np.load(OUTPUT_DIR / "X.npy").copy()
    norm_unreg = np.linalg.norm(X_unreg, "fro")

    run_solver("solve", "--regularization", "10.0")
    X_reg = np.load(OUTPUT_DIR / "X.npy")
    norm_reg = np.linalg.norm(X_reg, "fro")

    assert norm_reg < norm_unreg, (
        f"regularization should reduce norm: unreg={norm_unreg:.4f}, reg={norm_reg:.4f}"
    )


def test_refine_flag_accepted():
    """verify --refine flag is accepted with an integer value."""
    result = run_solver("solve", "--refine", "3")
    assert result.returncode == 0, f"solve with --refine failed: {result.stderr}"


def test_refine_creates_residual_history():
    """verify residual_history is a list when --refine is provided."""
    run_solver("solve", "--refine", "3")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert metrics["residual_history"] is not None, (
        "residual_history should not be null when --refine is used"
    )
    assert isinstance(metrics["residual_history"], list), (
        "residual_history should be a list"
    )


def test_refine_history_length_matches_iterations():
    """verify residual_history has correct number of entries."""
    run_solver("solve", "--refine", "3")

    metrics = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    assert len(metrics["residual_history"]) == 3, (
        f"residual_history should have 3 entries, got {len(metrics['residual_history'])}"
    )


def test_refine_improves_or_maintains_residual():
    """verify final residual after refinement is ≤ initial residual."""
    run_solver("solve")
    metrics_initial = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    initial_residual = metrics_initial["relative_residual"]

    run_solver("solve", "--refine", "3")
    metrics_refined = json.loads((OUTPUT_DIR / "metrics.json").read_text())
    final_residual = metrics_refined["relative_residual"]

    assert final_residual <= initial_residual * 1.01, (
        f"refined residual {final_residual:.2e} should be ≤ initial {initial_residual:.2e}"
    )


def test_verify_command_exists():
    """verify that verify command is recognized."""
    run_solver("solve")

    result = run_solver("verify")
    assert "unknown command" not in result.stderr.lower(), (
        "verify command should be recognized"
    )


def test_verify_prints_relative_residual():
    """verify that verify command prints relative_residual to stdout."""
    run_solver("solve")
    result = run_solver("verify")

    assert "relative_residual:" in result.stdout.lower(), (
        f"verify should print 'relative_residual: <value>', got: {result.stdout}"
    )


def test_verify_prints_solution_norm():
    """verify that verify command prints solution_norm to stdout."""
    run_solver("solve")
    result = run_solver("verify")

    assert "solution_norm:" in result.stdout.lower(), (
        f"verify should print 'solution_norm: <value>', got: {result.stdout}"
    )


def test_verify_exits_zero_for_good_solution():
    """verify that verify exits with code 0 when relative residual ≤ 1e-6."""
    run_solver("solve")
    result = run_solver("verify")

    assert result.returncode == 0, (
        f"verify should exit 0 for good solution, got {result.returncode}"
    )


def test_verify_exits_one_for_bad_solution():
    """verify that verify exits with code 1 when relative residual > 1e-6."""
    A, B, C = load_input_matrices()
    X_bad = np.zeros((A.shape[1], B.shape[0]))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    np.save(OUTPUT_DIR / "X.npy", X_bad)

    result = run_solver("verify")
    assert result.returncode == 1, (
        f"verify should exit 1 for bad solution, got {result.returncode}"
    )


def test_analyze_command_exists():
    """verify that analyze command is recognized and exits with code 0."""
    result = run_solver("analyze")
    assert result.returncode == 0, f"analyze command failed: {result.stderr}"


def test_analyze_prints_a_shape():
    """verify analyze command prints A_shape in correct format."""
    result = run_solver("analyze")
    A = np.load(INPUT_DIR / "A.npy")

    expected = f"A_shape: {A.shape[0]},{A.shape[1]}"
    assert expected in result.stdout, (
        f"analyze should print '{expected}', got: {result.stdout}"
    )


def test_analyze_prints_b_shape():
    """verify analyze command prints B_shape in correct format."""
    result = run_solver("analyze")
    B = np.load(INPUT_DIR / "B.npy")

    expected = f"B_shape: {B.shape[0]},{B.shape[1]}"
    assert expected in result.stdout, (
        f"analyze should print '{expected}', got: {result.stdout}"
    )


def test_analyze_prints_x_shape():
    """verify analyze command prints X_shape in correct format."""
    result = run_solver("analyze")
    A = np.load(INPUT_DIR / "A.npy")
    B = np.load(INPUT_DIR / "B.npy")

    expected = f"X_shape: {A.shape[1]},{B.shape[0]}"
    assert expected in result.stdout, (
        f"analyze should print '{expected}', got: {result.stdout}"
    )


def test_analyze_prints_problem_size():
    """verify analyze command prints problem_size in correct format."""
    result = run_solver("analyze")
    A = np.load(INPUT_DIR / "A.npy")
    B = np.load(INPUT_DIR / "B.npy")

    expected_size = A.shape[1] * B.shape[0]
    expected = f"problem_size: {expected_size}"
    assert expected in result.stdout, (
        f"analyze should print '{expected}', got: {result.stdout}"
    )


def test_analyze_prints_numerical_ranks():
    """verify analyze command prints numerical_rank_A and numerical_rank_B."""
    result = run_solver("analyze")

    assert "numerical_rank_A:" in result.stdout, (
        "analyze should print numerical_rank_A"
    )
    assert "numerical_rank_B:" in result.stdout, (
        "analyze should print numerical_rank_B"
    )


def test_compare_command_exists():
    """verify that compare command is recognized and exits with code 0."""
    result = run_solver("compare")
    assert result.returncode == 0, f"compare command failed: {result.stderr}"


def test_compare_creates_comparison_json():
    """verify compare command creates /app/output/comparison.json."""
    run_solver("compare")

    comparison_path = OUTPUT_DIR / "comparison.json"
    assert comparison_path.exists(), f"comparison.json not created at {comparison_path}"


def test_compare_json_has_required_fields():
    """verify comparison.json has all required fields."""
    run_solver("compare")

    comparison = json.loads((OUTPUT_DIR / "comparison.json").read_text())

    required_fields = ["svd_residual", "qr_residual", "solution_difference", "better_method"]
    for field in required_fields:
        assert field in comparison, f"comparison missing required field: {field}"


def test_compare_better_method_is_valid():
    """verify better_method is either svd or qr."""
    run_solver("compare")

    comparison = json.loads((OUTPUT_DIR / "comparison.json").read_text())
    assert comparison["better_method"] in ("svd", "qr"), (
        f"better_method should be svd or qr, got {comparison['better_method']}"
    )


def test_compare_better_method_has_lower_residual():
    """verify better_method corresponds to the method with lower residual."""
    run_solver("compare")

    comparison = json.loads((OUTPUT_DIR / "comparison.json").read_text())

    if comparison["svd_residual"] <= comparison["qr_residual"]:
        expected_better = "svd"
    else:
        expected_better = "qr"

    assert comparison["better_method"] == expected_better, (
        f"better_method should be {expected_better}, got {comparison['better_method']}"
    )


def test_no_numpy_kron_in_source():
    """verify that numpy.kron or np.kron is not used in the solver implementation."""
    if not SOLVER_SCRIPT.exists():
        return

    source = SOLVER_SCRIPT.read_text()

    kron_patterns = ["np.kron", "numpy.kron", "kron("]
    for pattern in kron_patterns:
        assert pattern not in source, (
            f"solver must not use kronecker product: found '{pattern}'"
        )


def test_solve_with_square_matrices():
    """verify solver works correctly for square A and B matrices."""
    import shutil

    backup_dir = Path("/tmp/factorization_backup")
    backup_dir.mkdir(exist_ok=True)

    try:
        for f in ["A.npy", "B.npy", "C.npy"]:
            shutil.copy(INPUT_DIR / f, backup_dir / f)

        np.random.seed(123)
        n = 5
        A = np.random.randn(n, n)
        B = np.random.randn(n, n)
        X_ref = np.random.randn(n, n)
        C = A @ X_ref @ B

        np.save(INPUT_DIR / "A.npy", A)
        np.save(INPUT_DIR / "B.npy", B)
        np.save(INPUT_DIR / "C.npy", C)

        result = run_solver("solve")
        assert result.returncode == 0, f"solve failed for square matrices: {result.stderr}"

        X = np.load(OUTPUT_DIR / "X.npy")
        rel_residual = compute_relative_residual(A, X, B, C)
        assert rel_residual <= 1e-8, (
            f"square matrix residual {rel_residual:.2e} exceeds threshold"
        )

    finally:
        for f in ["A.npy", "B.npy", "C.npy"]:
            shutil.copy(backup_dir / f, INPUT_DIR / f)


def test_solve_with_tall_a_matrix():
    """verify solver works correctly when A is a tall matrix."""
    import shutil

    backup_dir = Path("/tmp/factorization_backup")
    backup_dir.mkdir(exist_ok=True)

    try:
        for f in ["A.npy", "B.npy", "C.npy"]:
            shutil.copy(INPUT_DIR / f, backup_dir / f)

        np.random.seed(456)
        m, n, p, q = 10, 4, 3, 6
        A = np.random.randn(m, n)
        B = np.random.randn(p, q)
        X_ref = np.random.randn(n, p)
        C = A @ X_ref @ B

        np.save(INPUT_DIR / "A.npy", A)
        np.save(INPUT_DIR / "B.npy", B)
        np.save(INPUT_DIR / "C.npy", C)

        result = run_solver("solve")
        assert result.returncode == 0, f"solve failed for tall A: {result.stderr}"

        X = np.load(OUTPUT_DIR / "X.npy")
        assert X.shape == (n, p), f"wrong shape for tall A case: {X.shape}"

        rel_residual = compute_relative_residual(A, X, B, C)
        assert rel_residual <= 1e-8, f"tall A residual {rel_residual:.2e} exceeds threshold"

    finally:
        for f in ["A.npy", "B.npy", "C.npy"]:
            shutil.copy(backup_dir / f, INPUT_DIR / f)


def test_solve_with_wide_b_matrix():
    """verify solver works correctly when B is a wide matrix."""
    import shutil

    backup_dir = Path("/tmp/factorization_backup")
    backup_dir.mkdir(exist_ok=True)

    try:
        for f in ["A.npy", "B.npy", "C.npy"]:
            shutil.copy(INPUT_DIR / f, backup_dir / f)

        np.random.seed(789)
        m, n, p, q = 5, 4, 3, 8
        A = np.random.randn(m, n)
        B = np.random.randn(p, q)
        X_ref = np.random.randn(n, p)
        C = A @ X_ref @ B

        np.save(INPUT_DIR / "A.npy", A)
        np.save(INPUT_DIR / "B.npy", B)
        np.save(INPUT_DIR / "C.npy", C)

        result = run_solver("solve")
        assert result.returncode == 0, f"solve failed for wide B: {result.stderr}"

        X = np.load(OUTPUT_DIR / "X.npy")
        rel_residual = compute_relative_residual(A, X, B, C)
        assert rel_residual <= 1e-8, f"wide B residual {rel_residual:.2e} exceeds threshold"

    finally:
        for f in ["A.npy", "B.npy", "C.npy"]:
            shutil.copy(backup_dir / f, INPUT_DIR / f)
