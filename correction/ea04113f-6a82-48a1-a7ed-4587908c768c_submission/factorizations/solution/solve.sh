#!/bin/bash

cat > /app/solver.py << 'SOLVER_EOF'
#!/usr/bin/env python3
"""kronecker-free matrix equation solver.

solves A @ X @ B = C for X without forming the explicit kronecker product.
supports multiple solving methods, iterative refinement, and regularization.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import linalg


INPUT_DIR = Path("/app")
OUTPUT_DIR = Path("/app/output")


def load_matrices() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """load A, B, C matrices from input directory."""
    try:
        A = np.load(INPUT_DIR / "A.npy")
        B = np.load(INPUT_DIR / "B.npy")
        C = np.load(INPUT_DIR / "C.npy")
        return A, B, C
    except FileNotFoundError:
        print("error: missing input file", file=sys.stderr)
        sys.exit(1)


def compute_numerical_rank(M: np.ndarray, tol: float = 1e-10) -> int:
    """compute numerical rank using singular value threshold."""
    s = linalg.svd(M, compute_uv=False)
    threshold = tol * s[0] if len(s) > 0 else 0
    return int(np.sum(s > threshold))


def solve_svd(
    A: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    regularization: float | None = None,
) -> np.ndarray:
    """solve A @ X @ B = C using svd factorization."""
    U_A, s_A, Vt_A = linalg.svd(A, full_matrices=False)
    U_B, s_B, Vt_B = linalg.svd(B, full_matrices=False)

    D = U_A.T @ C @ Vt_B.T

    n = A.shape[1]
    p = B.shape[0]

    Y = np.zeros((len(s_A), len(s_B)), dtype=np.float64)

    for i in range(len(s_A)):
        for j in range(len(s_B)):
            if regularization is not None and regularization > 0:
                denom = s_A[i] ** 2 * s_B[j] ** 2 + regularization
                Y[i, j] = D[i, j] * s_A[i] * s_B[j] / denom
            else:
                if s_A[i] > 1e-15 and s_B[j] > 1e-15:
                    Y[i, j] = D[i, j] / (s_A[i] * s_B[j])
                else:
                    Y[i, j] = 0.0

    X = Vt_A.T @ Y @ U_B.T

    return X.astype(np.float64)


def solve_qr(
    A: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    regularization: float | None = None,
) -> np.ndarray:
    """solve A @ X @ B = C using qr factorization."""
    Q_A, R_A = linalg.qr(A, mode='economic')
    Q_B, R_B = linalg.qr(B.T, mode='economic')

    D = Q_A.T @ C @ Q_B

    n = A.shape[1]
    p = B.shape[0]

    if regularization is not None and regularization > 0:
        Y = np.zeros((n, p), dtype=np.float64)
        for j in range(p):
            for i in range(n):
                r_a = R_A[i, i] if i < R_A.shape[0] and i < R_A.shape[1] else 0
                r_b = R_B[j, j] if j < R_B.shape[0] and j < R_B.shape[1] else 0
                if abs(r_a) > 1e-15 and abs(r_b) > 1e-15:
                    denom = r_a ** 2 * r_b ** 2 + regularization
                    if i < D.shape[0] and j < D.shape[1]:
                        Y[i, j] = D[i, j] * r_a * r_b / denom
    else:
        Y = linalg.solve_triangular(R_A, D, lower=False)
        Y = linalg.solve_triangular(R_B, Y.T, lower=False).T

    return Y.astype(np.float64)


def solve_matrix_equation(
    A: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    method: str = "svd",
    regularization: float | None = None,
) -> np.ndarray:
    """solve A @ X @ B = C using specified method."""
    if method == "svd":
        return solve_svd(A, B, C, regularization)
    elif method == "qr":
        return solve_qr(A, B, C, regularization)
    else:
        raise ValueError(f"unknown method: {method}")


def iterative_refinement(
    A: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    X: np.ndarray,
    iterations: int,
    method: str = "svd",
) -> tuple[np.ndarray, list[float]]:
    """perform iterative refinement on the solution."""
    residual_history = []
    
    for _ in range(iterations):
        R = C - A @ X @ B
        dX = solve_matrix_equation(A, B, R, method=method)
        X = X + dX
        
        rel_residual = compute_relative_residual(A, X, B, C)
        residual_history.append(rel_residual)
    
    return X, residual_history


def compute_relative_residual(
    A: np.ndarray, X: np.ndarray, B: np.ndarray, C: np.ndarray
) -> float:
    """compute ||A @ X @ B - C||_F / ||C||_F."""
    residual = A @ X @ B - C
    return float(np.linalg.norm(residual, "fro") / np.linalg.norm(C, "fro"))


def cmd_solve(method: str, regularization: float | None, refine: int | None):
    """solve command implementation."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    A, B, C = load_matrices()
    
    X = solve_matrix_equation(A, B, C, method=method, regularization=regularization)
    
    residual_history = None
    if refine is not None and refine > 0:
        X, residual_history = iterative_refinement(A, B, C, X, refine, method=method)
    
    rel_residual = compute_relative_residual(A, X, B, C)
    cond_A = float(np.linalg.cond(A))
    cond_B = float(np.linalg.cond(B))
    
    np.save(OUTPUT_DIR / "X.npy", X)
    
    metrics = {
        "relative_residual": rel_residual,
        "condition_A": cond_A,
        "condition_B": cond_B,
        "effective_condition": cond_A * cond_B,
        "regularization": regularization,
        "method": method,
        "solution_shape": list(X.shape),
        "solution_norm": float(np.linalg.norm(X, "fro")),
        "residual_history": residual_history,
        "numerical_rank_A": compute_numerical_rank(A),
        "numerical_rank_B": compute_numerical_rank(B),
    }
    
    with open(OUTPUT_DIR / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)


def cmd_analyze():
    """analyze command implementation."""
    A, B, C = load_matrices()
    
    m, n = A.shape
    p, q = B.shape
    
    print(f"A_shape: {m},{n}")
    print(f"B_shape: {p},{q}")
    print(f"C_shape: {m},{q}")
    print(f"X_shape: {n},{p}")
    print(f"condition_A: {np.linalg.cond(A):.6e}")
    print(f"condition_B: {np.linalg.cond(B):.6e}")
    print(f"numerical_rank_A: {compute_numerical_rank(A)}")
    print(f"numerical_rank_B: {compute_numerical_rank(B)}")
    print(f"problem_size: {n * p}")


def cmd_verify():
    """verify command implementation."""
    A, B, C = load_matrices()
    
    try:
        X = np.load(OUTPUT_DIR / "X.npy")
    except FileNotFoundError:
        print("error: X.npy not found in output directory", file=sys.stderr)
        sys.exit(1)
    
    rel_residual = compute_relative_residual(A, X, B, C)
    sol_norm = float(np.linalg.norm(X, "fro"))
    
    print(f"relative_residual: {rel_residual:.6e}")
    print(f"solution_norm: {sol_norm:.6e}")
    
    if rel_residual <= 1e-6:
        sys.exit(0)
    else:
        sys.exit(1)


def cmd_compare():
    """compare command implementation."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    A, B, C = load_matrices()
    
    X_svd = solve_matrix_equation(A, B, C, method="svd")
    X_qr = solve_matrix_equation(A, B, C, method="qr")
    
    svd_residual = compute_relative_residual(A, X_svd, B, C)
    qr_residual = compute_relative_residual(A, X_qr, B, C)
    
    solution_difference = float(np.linalg.norm(X_svd - X_qr, "fro"))
    
    if svd_residual <= qr_residual:
        better_method = "svd"
    else:
        better_method = "qr"
    
    comparison = {
        "svd_residual": svd_residual,
        "qr_residual": qr_residual,
        "solution_difference": solution_difference,
        "better_method": better_method,
    }
    
    with open(OUTPUT_DIR / "comparison.json", "w") as f:
        json.dump(comparison, f, indent=2)


def main():
    parser = argparse.ArgumentParser(
        description="kronecker-free matrix equation solver"
    )
    subparsers = parser.add_subparsers(dest="command", help="available commands")
    
    solve_parser = subparsers.add_parser("solve", help="solve A @ X @ B = C")
    solve_parser.add_argument(
        "--regularization",
        type=float,
        default=None,
        help="tikhonov regularization parameter",
    )
    solve_parser.add_argument(
        "--method",
        choices=["svd", "qr"],
        default="svd",
        help="factorization method to use",
    )
    solve_parser.add_argument(
        "--refine",
        type=int,
        default=None,
        help="number of iterative refinement iterations",
    )
    
    subparsers.add_parser("analyze", help="analyze problem structure")
    subparsers.add_parser("verify", help="verify solution quality")
    subparsers.add_parser("compare", help="compare svd and qr methods")
    
    args = parser.parse_args()
    
    if args.command == "solve":
        cmd_solve(args.method, args.regularization, args.refine)
    elif args.command == "analyze":
        cmd_analyze()
    elif args.command == "verify":
        cmd_verify()
    elif args.command == "compare":
        cmd_compare()
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
SOLVER_EOF

chmod +x /app/solver.py

python /app/solver.py solve
python /app/solver.py verify
