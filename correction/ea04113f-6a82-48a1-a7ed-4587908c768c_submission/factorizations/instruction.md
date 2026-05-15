# kronecker-free matrix equation solver

build a python cli tool at `/app/solver.py` that solves the matrix equation `A @ X @ B = C` for `X` without explicitly forming the kronecker product.

## background

the equation `A @ X @ B = C` can be vectorized as `(B.T ⊗ A) @ vec(X) = vec(C)`, but forming the kronecker product explicitly is memory-prohibitive for large matrices. instead, use factorization-based approaches that operate directly on the structured problem.

## requirements

### input file loading
- load matrix `A` from `/app/A.npy` (shape m×n, float64)
- load matrix `B` from `/app/B.npy` (shape p×q, float64)
- load matrix `C` from `/app/C.npy` (shape m×q, float64)
- the solution `X` must have shape n×p and dtype float64
- if any input file is missing, exit with code 1 and print `error: missing input file` to stderr

### solve command

`python /app/solver.py solve [--regularization LAMBDA] [--method METHOD] [--refine ITERATIONS]`

solves `A @ X @ B = C` for `X`.

#### basic solving
- the implementation must not use `numpy.kron()` or any explicit kronecker product construction
- write solution matrix `X` to `/app/output/X.npy`
- write metrics to `/app/output/metrics.json`

#### regularization (--regularization LAMBDA)
- if provided, apply tikhonov regularization with parameter λ
- tikhonov regularization minimizes `||A @ X @ B - C||_F^2 + λ * ||X||_F^2`
- when regularization is applied, the solution will differ from the unregularized solution
- tikhonov regularization reduces the frobenius norm of the solution compared to unregularized

#### method selection (--method METHOD)
- `--method svd` (default): use singular value decomposition
- `--method qr`: use qr factorization with least squares
- both methods must produce solutions with relative residual ≤ 1e-8 for well-conditioned problems
- the method used must be recorded in metrics.json

#### iterative refinement (--refine ITERATIONS)
- if provided, perform ITERATIONS rounds of iterative refinement after the initial solve
- iterative refinement computes the residual `R = C - A @ X @ B`, solves for correction `dX` from `A @ dX @ B = R`, and updates `X = X + dX`
- each refinement iteration should reduce the residual (for well-conditioned problems)
- record the residual history in metrics.json as a list of residuals after each refinement step

### metrics output format

the metrics file `/app/output/metrics.json` must contain:

```json
{
  "relative_residual": <float>,
  "condition_A": <float>,
  "condition_B": <float>,
  "effective_condition": <float>,
  "regularization": <float or null>,
  "method": "<string>",
  "solution_shape": [<int>, <int>],
  "solution_norm": <float>,
  "residual_history": [<float>, ...] or null,
  "numerical_rank_A": <int>,
  "numerical_rank_B": <int>
}
```

- `relative_residual`: computed as `||A @ X @ B - C||_F / ||C||_F`
- `condition_A`: condition number of matrix A (2-norm)
- `condition_B`: condition number of matrix B (2-norm)
- `effective_condition`: product of condition_A and condition_B
- `regularization`: the λ value if regularization was applied, otherwise `null`
- `method`: either `"svd"` or `"qr"` depending on which method was used
- `solution_shape`: the shape of X as a list `[n, p]`
- `solution_norm`: frobenius norm of the solution X
- `residual_history`: if refinement was used, list of relative residuals after each iteration; otherwise `null`
- `numerical_rank_A`: numerical rank of A (count of singular values > 1e-10 * max singular value)
- `numerical_rank_B`: numerical rank of B (count of singular values > 1e-10 * max singular value)

### solution accuracy
- for well-conditioned problems without regularization, the relative residual should be ≤ 1e-8
- for regularized problems, accuracy depends on the regularization parameter
- the solver must work correctly for any valid matrix dimensions (square, tall, wide matrices)
- when refinement is used, the final residual should be less than or equal to the initial residual

### analyze command

`python /app/solver.py analyze`

analyzes the problem structure without solving:
- compute and print matrix properties to stdout
- output format (one per line):
  ```
  A_shape: <m>,<n>
  B_shape: <p>,<q>
  C_shape: <m>,<q>
  X_shape: <n>,<p>
  condition_A: <value>
  condition_B: <value>
  numerical_rank_A: <value>
  numerical_rank_B: <value>
  problem_size: <n*p>
  ```
- exit with code 0

### verify command

`python /app/solver.py verify`

- read `X` from `/app/output/X.npy`
- load `A`, `B`, `C` from `/app/`
- compute and print the relative residual to stdout in format: `relative_residual: <value>`
- print the solution norm in format: `solution_norm: <value>`
- exit with code 0 if the relative residual is ≤ 1e-6, otherwise exit with code 1

### compare command

`python /app/solver.py compare`

compares svd and qr methods:
- solve using both methods (without regularization)
- write comparison to `/app/output/comparison.json`:
  ```json
  {
    "svd_residual": <float>,
    "qr_residual": <float>,
    "solution_difference": <float>,
    "better_method": "<string>"
  }
  ```
- `solution_difference`: frobenius norm of difference between the two solutions
- `better_method`: `"svd"` or `"qr"` depending on which achieved lower residual
- exit with code 0

## notes
- all output files must be created in `/app/output/`
- ensure `/app/output/` directory exists before writing
- input matrices are in `/app/`
- the standard library and numpy/scipy are available
