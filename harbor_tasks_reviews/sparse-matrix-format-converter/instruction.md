There's a sparse matrix benchmark suite at /app/project/ that needs a CLI tool built from scratch. The project has test matrices in /app/project/matrices/ stored in Matrix Market (.mtx) format and a skeleton CLI entry point at /app/project/cli.py. Several helper modules exist in the project directory with partial implementations — you must complete and use them rather than reimplementing their functionality inline.

## Core Requirements

Implement the CLI so that `python3 /app/project/cli.py analyze /app/project/matrices/` scans all .mtx files in the directory, and for each matrix:

1. **Loads it** — but you must handle Matrix Market symmetry correctly. Note that `scipy.io.mmread` automatically expands symmetric/skew-symmetric/hermitian matrices to full storage. However, you must NOT rely solely on mmread's behavior — you must also use `mm_parser.py`'s `parse_mm_header` function to detect the symmetry type from the .mtx header and record it in the report. For skew-symmetric matrices specifically, you must verify the expansion is correct: the full matrix must satisfy A + A^T = 0 (anti-symmetry). After loading, always call `sum_duplicates()` on the COO matrix to merge any duplicate entries.

2. **Converts it** into CSR, CSC, BSR (block sizes 2×2 and 4×4), and SELL-C-σ (slice size C=4, σ=1 i.e. no reordering) formats using your own conversion routines in /app/project/sparse_convert.py. Do NOT call any scipy sparse convenience conversion methods (`.tocsr(`, `.tocsc(`, `.tocoo(`, `.tobsr(`) anywhere in sparse_convert.py — implement the index-array construction yourself from raw COO triplets. Tests perform a substring check on the raw source code.

3. **Benchmarks** sparse matrix-vector multiply (SpMV) wall-clock time for each format (CSR, CSC, COO, BSR 2×2, BSR 4×4, SELL-C-σ) averaged over 50 runs with a fixed random vector (seed 42). You must implement the SELL-C-σ SpMV yourself — it cannot use scipy. Complete the `benchmark_spmv` function in `/app/project/benchmark.py` and use it from cli.py.

4. **Computes sparsity analysis metrics** — complete the functions in `/app/project/analysis.py` (`compute_bandwidth`, `compute_diagonal_dominance`, `compute_block_coverage`) and call them from cli.py. Do not reimplement this logic inline in cli.py.

5. **Writes a JSON report** to /app/project/results/report.json.

## SELL-C-σ Format

SELL-C-σ (Sliced ELLPACK with slice size C and sorting width σ) is a format that partitions rows into slices of C consecutive rows. Within each slice, rows are padded to the length of the longest row in that slice. With σ=1, no row reordering is performed.

Your `coo_to_sell_c_sigma` function must return a tuple `(slice_starts, col_indices, values, slice_widths, C)` where:
- `slice_starts`: int array of length (num_slices+1), cumulative offset into the flat arrays for each slice. `slice_starts[s]` = sum of (C × slice_width) for all slices before s.
- `col_indices`: flat int array — for each slice, a C×W column-major block where W is the max nnz per row in that slice. Padding positions use column index -1.
- `values`: flat float array — same layout as col_indices, padding positions use 0.0.
- `slice_widths`: int array of length num_slices, the max nnz per row in each slice.
- `C`: the slice size (always 4).

Within each slice, the data is stored in **column-major** order: for a slice with rows [r0,r1,r2,r3] and width W, position `col * C + local_row` in the slice's block gives the col_index/value for the `col`-th nonzero of that row.

## Report Format

The report must be a JSON object keyed by matrix filename. Each entry must contain:
- `nnz` — number of nonzeros after symmetry expansion and duplicate summing
- `shape` — two-element list [rows, cols]
- `density` — nnz/(rows×cols)
- `bandwidth` — maximum |row−col| over all nonzeros
- `diagonal_dominance` — fraction of nonzeros on the main diagonal
- `block_coverage_2x2` and `block_coverage_4x4` — ratio of nnz to total element slots in all occupied blocks of that size (e.g. if 10 nonzeros occupy 3 distinct 2×2 blocks, coverage = 10/(3×4) ≈ 0.833)
- `symmetry` — string: one of "general", "symmetric", "skew-symmetric", "hermitian" (from the .mtx header)
- `nnz_per_row_std` — standard deviation of the number of nonzeros per row (use `stats.py` `compute_nnz_per_row`)
- `spmv_times` — object mapping format name to average seconds
- `recommended_format` — the format string with lowest SpMV time

The exact keys in `spmv_times` must be: `csr`, `csc`, `coo`, `bsr_2x2`, `bsr_4x4`, `sell_c_sigma`. The `recommended_format` value must use one of these exact key strings.

All floating-point values must be rounded to 8 decimal places.

## Source Code Constraints

- `sparse_convert.py` must NOT contain the literal substrings `.tocsr(`, `.tocsc(`, `.tocoo(`, `.tobsr(` anywhere — not in code, comments, docstrings, or strings.
- `cli.py` must NOT contain `.tocsr(`, `.tocsc(`, `.tobsr(` (using `.tocoo(` in cli.py for input normalization is acceptable).
- `cli.py` must import and use `coo_to_csr`, `coo_to_csc`, `coo_to_bsr`, `coo_to_sell_c_sigma` from `sparse_convert.py`.
- `cli.py` must import and call functions from `analysis.py`, `benchmark.py`, and `stats.py`.
- `cli.py` must use `parse_mm_header` from `mm_parser.py` to detect symmetry.
