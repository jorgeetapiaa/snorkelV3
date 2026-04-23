#!/bin/bash
set -e

# ── Complete analysis.py ──
cat > /app/project/analysis.py << 'PYEOF'
"""Sparsity pattern analysis utilities."""
import numpy as np


def compute_bandwidth(rows, cols):
    rows = np.asarray(rows, dtype=np.int64)
    cols = np.asarray(cols, dtype=np.int64)
    if len(rows) == 0:
        return 0
    return int(np.max(np.abs(rows - cols)))


def compute_diagonal_dominance(rows, cols, nnz):
    if nnz == 0:
        return 0.0
    rows = np.asarray(rows)
    cols = np.asarray(cols)
    return float(np.sum(rows == cols)) / nnz


def compute_block_coverage(rows, cols, nnz, blocksize):
    br, bc = blocksize
    rows = np.asarray(rows)
    cols = np.asarray(cols)
    block_r = rows // br
    block_c = cols // bc
    unique_blocks = len(set(zip(block_r.tolist(), block_c.tolist())))
    total_slots = unique_blocks * br * bc
    if total_slots == 0:
        return 0.0
    return nnz / total_slots
PYEOF

# ── Complete benchmark.py ──
cat > /app/project/benchmark.py << 'PYEOF'
"""Benchmarking utilities for SpMV operations."""
import time
import numpy as np


def benchmark_spmv(matrix, vector, n_runs=50):
    times = []
    for _ in range(n_runs):
        t0 = time.perf_counter()
        matrix.dot(vector)
        t1 = time.perf_counter()
        times.append(t1 - t0)
    return sum(times) / len(times)


def benchmark_sell_c_sigma_spmv(slice_starts, col_indices, values,
                                 slice_widths, C, x, nrows, n_runs=50):
    slice_starts = np.asarray(slice_starts)
    col_indices = np.asarray(col_indices)
    values = np.asarray(values)
    slice_widths = np.asarray(slice_widths)
    num_slices = len(slice_widths)

    def _spmv():
        y = np.zeros(nrows)
        for s in range(num_slices):
            W = slice_widths[s]
            if W == 0:
                continue
            base = slice_starts[s]
            for col_off in range(W):
                for lr in range(C):
                    gr = s * C + lr
                    if gr >= nrows:
                        break
                    idx = base + col_off * C + lr
                    c = col_indices[idx]
                    if c >= 0:
                        y[gr] += values[idx] * x[c]
        return y

    times = []
    for _ in range(n_runs):
        t0 = time.perf_counter()
        _spmv()
        t1 = time.perf_counter()
        times.append(t1 - t0)
    return sum(times) / len(times)
PYEOF

# ── Implement sparse_convert.py ──
cat > /app/project/sparse_convert.py << 'PYEOF'
"""Sparse matrix format conversion — hand-rolled index construction."""
import numpy as np


def coo_to_csr(rows, cols, data, shape):
    rows = np.asarray(rows, dtype=np.intp)
    cols = np.asarray(cols, dtype=np.intp)
    data = np.asarray(data, dtype=np.float64)
    nrows = shape[0]
    nnz = len(data)

    indptr = np.zeros(nrows + 1, dtype=np.intp)
    for r in rows:
        indptr[r + 1] += 1
    np.cumsum(indptr, out=indptr)

    indices = np.empty(nnz, dtype=np.intp)
    out_data = np.empty(nnz, dtype=np.float64)
    pos = indptr.copy()
    for k in range(nnz):
        r = rows[k]
        dest = pos[r]
        indices[dest] = cols[k]
        out_data[dest] = data[k]
        pos[r] += 1

    for i in range(nrows):
        s, e = indptr[i], indptr[i + 1]
        if e - s > 1:
            order = np.argsort(indices[s:e])
            indices[s:e] = indices[s:e][order]
            out_data[s:e] = out_data[s:e][order]

    return indptr, indices, out_data


def coo_to_csc(rows, cols, data, shape):
    rows = np.asarray(rows, dtype=np.intp)
    cols = np.asarray(cols, dtype=np.intp)
    data = np.asarray(data, dtype=np.float64)
    ncols = shape[1]
    nnz = len(data)

    indptr = np.zeros(ncols + 1, dtype=np.intp)
    for c in cols:
        indptr[c + 1] += 1
    np.cumsum(indptr, out=indptr)

    indices = np.empty(nnz, dtype=np.intp)
    out_data = np.empty(nnz, dtype=np.float64)
    pos = indptr.copy()
    for k in range(nnz):
        c = cols[k]
        dest = pos[c]
        indices[dest] = rows[k]
        out_data[dest] = data[k]
        pos[c] += 1

    for j in range(ncols):
        s, e = indptr[j], indptr[j + 1]
        if e - s > 1:
            order = np.argsort(indices[s:e])
            indices[s:e] = indices[s:e][order]
            out_data[s:e] = out_data[s:e][order]

    return indptr, indices, out_data


def coo_to_bsr(rows, cols, data, shape, blocksize):
    rows = np.asarray(rows, dtype=np.intp)
    cols = np.asarray(cols, dtype=np.intp)
    data = np.asarray(data, dtype=np.float64)
    br, bc = blocksize
    mb = (shape[0] + br - 1) // br

    block_r = rows // br
    block_c = cols // bc
    local_r = rows % br
    local_c = cols % bc

    block_map = {}
    for k in range(len(data)):
        key = (int(block_r[k]), int(block_c[k]))
        if key not in block_map:
            block_map[key] = np.zeros((br, bc), dtype=np.float64)
        block_map[key][local_r[k], local_c[k]] += data[k]

    indptr = np.zeros(mb + 1, dtype=np.intp)
    for (bi, _) in block_map:
        indptr[bi + 1] += 1
    np.cumsum(indptr, out=indptr)

    nblocks = len(block_map)
    indices = np.empty(nblocks, dtype=np.intp)
    bdata = np.empty((nblocks, br, bc), dtype=np.float64)
    pos = indptr.copy()

    for (bi, bj), blk in block_map.items():
        dest = pos[bi]
        indices[dest] = bj
        bdata[dest] = blk
        pos[bi] += 1

    for i in range(mb):
        s, e = indptr[i], indptr[i + 1]
        if e - s > 1:
            order = np.argsort(indices[s:e])
            indices[s:e] = indices[s:e][order]
            bdata[s:e] = bdata[s:e][order]

    return indptr, indices, bdata


def coo_to_sell_c_sigma(rows, cols, data, shape, C=4, sigma=1):
    rows = np.asarray(rows, dtype=np.intp)
    cols = np.asarray(cols, dtype=np.intp)
    data = np.asarray(data, dtype=np.float64)
    nrows = shape[0]
    num_slices = (nrows + C - 1) // C

    # Build per-row lists of (col, val)
    row_entries = [[] for _ in range(nrows)]
    for k in range(len(data)):
        row_entries[rows[k]].append((cols[k], data[k]))
    # Sort each row by column
    for r in range(nrows):
        row_entries[r].sort()

    slice_widths = np.zeros(num_slices, dtype=np.intp)
    for s in range(num_slices):
        max_w = 0
        for lr in range(C):
            gr = s * C + lr
            if gr < nrows:
                max_w = max(max_w, len(row_entries[gr]))
        slice_widths[s] = max_w

    # Build slice_starts
    slice_starts = np.zeros(num_slices + 1, dtype=np.intp)
    for s in range(num_slices):
        slice_starts[s + 1] = slice_starts[s] + C * slice_widths[s]

    total_size = int(slice_starts[num_slices])
    col_indices = np.full(total_size, -1, dtype=np.intp)
    values = np.zeros(total_size, dtype=np.float64)

    for s in range(num_slices):
        W = slice_widths[s]
        base = slice_starts[s]
        for lr in range(C):
            gr = s * C + lr
            if gr >= nrows:
                break
            entries = row_entries[gr]
            for col_off, (c, v) in enumerate(entries):
                idx = base + col_off * C + lr
                col_indices[idx] = c
                values[idx] = v

    return slice_starts, col_indices, values, slice_widths, C
PYEOF

# ── Implement the full CLI ──
cat > /app/project/cli.py << 'PYEOF'
"""CLI for sparse matrix benchmark suite."""
import sys
import os
import json
import numpy as np
from scipy.io import mmread
from scipy import sparse
from sparse_convert import coo_to_csr, coo_to_csc, coo_to_bsr, coo_to_sell_c_sigma
from analysis import compute_bandwidth, compute_diagonal_dominance, compute_block_coverage
from benchmark import benchmark_spmv, benchmark_sell_c_sigma_spmv
from stats import compute_nnz_per_row
from mm_parser import parse_mm_header


def analyze(matrices_dir):
    report = {}
    n_runs = 50
    rng = np.random.default_rng(42)
    seed = 42

    mtx_files = sorted(f for f in os.listdir(matrices_dir) if f.endswith('.mtx'))

    for fname in mtx_files:
        path = os.path.join(matrices_dir, fname)

        # Detect symmetry from header
        header_info = parse_mm_header(path)
        symmetry = header_info['symmetry']

        # Load matrix — mmread automatically expands symmetric/skew-symmetric/hermitian
        mat = mmread(path)
        if not sparse.issparse(mat):
            mat = sparse.coo_matrix(mat)
        mat = mat.tocoo()
        mat.sum_duplicates()

        rows = mat.row.copy()
        cols = mat.col.copy()
        data = mat.data.copy()
        shape = mat.shape
        nnz = mat.nnz

        x = rng.standard_normal(shape[1])

        # Analysis using analysis.py functions
        bandwidth = compute_bandwidth(rows, cols)
        diagonal_dominance = compute_diagonal_dominance(rows, cols, nnz)
        density = nnz / (shape[0] * shape[1]) if shape[0] * shape[1] > 0 else 0.0
        bc_2x2 = compute_block_coverage(rows, cols, nnz, (2, 2))
        bc_4x4 = compute_block_coverage(rows, cols, nnz, (4, 4))

        # Stats
        nnz_row_info = compute_nnz_per_row(rows, shape[0])
        nnz_per_row_std = nnz_row_info['std']

        # Convert using custom routines
        csr_indptr, csr_indices, csr_data = coo_to_csr(rows, cols, data, shape)
        csc_indptr, csc_indices, csc_data = coo_to_csc(rows, cols, data, shape)
        bsr2_indptr, bsr2_indices, bsr2_data = coo_to_bsr(rows, cols, data, shape, (2, 2))
        bsr4_indptr, bsr4_indices, bsr4_data = coo_to_bsr(rows, cols, data, shape, (4, 4))
        sell_starts, sell_cols, sell_vals, sell_widths, sell_C = coo_to_sell_c_sigma(
            rows, cols, data, shape, C=4, sigma=1
        )

        # Build scipy objects for SpMV benchmarking
        csr_mat = sparse.csr_matrix((csr_data, csr_indices, csr_indptr), shape=shape)
        csc_mat = sparse.csc_matrix((csc_data, csc_indices, csc_indptr), shape=shape)
        coo_mat = sparse.coo_matrix((data, (rows, cols)), shape=shape)

        padded_shape_2 = (((shape[0] + 1) // 2) * 2, ((shape[1] + 1) // 2) * 2)
        padded_shape_4 = (((shape[0] + 3) // 4) * 4, ((shape[1] + 3) // 4) * 4)
        bsr2_mat = sparse.bsr_matrix((bsr2_data, bsr2_indices, bsr2_indptr), shape=padded_shape_2)
        bsr4_mat = sparse.bsr_matrix((bsr4_data, bsr4_indices, bsr4_indptr), shape=padded_shape_4)

        x_pad2 = np.zeros(padded_shape_2[1])
        x_pad2[:shape[1]] = x
        x_pad4 = np.zeros(padded_shape_4[1])
        x_pad4[:shape[1]] = x

        spmv_times = {
            "csr": round(benchmark_spmv(csr_mat, x, n_runs), 8),
            "csc": round(benchmark_spmv(csc_mat, x, n_runs), 8),
            "coo": round(benchmark_spmv(coo_mat, x, n_runs), 8),
            "bsr_2x2": round(benchmark_spmv(bsr2_mat, x_pad2, n_runs), 8),
            "bsr_4x4": round(benchmark_spmv(bsr4_mat, x_pad4, n_runs), 8),
            "sell_c_sigma": round(benchmark_sell_c_sigma_spmv(
                sell_starts, sell_cols, sell_vals, sell_widths, sell_C,
                x, shape[0], n_runs
            ), 8),
        }

        recommended = min(spmv_times, key=spmv_times.get)

        report[fname] = {
            "nnz": nnz,
            "shape": list(shape),
            "density": round(density, 8),
            "bandwidth": bandwidth,
            "diagonal_dominance": round(diagonal_dominance, 8),
            "block_coverage_2x2": round(bc_2x2, 8),
            "block_coverage_4x4": round(bc_4x4, 8),
            "symmetry": symmetry,
            "nnz_per_row_std": round(nnz_per_row_std, 8),
            "spmv_times": spmv_times,
            "recommended_format": recommended,
        }

    os.makedirs("/app/project/results", exist_ok=True)
    with open("/app/project/results/report.json", "w") as f:
        json.dump(report, f, indent=2)

    print(f"Report written for {len(report)} matrices.")


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 cli.py analyze <matrices_dir>")
        sys.exit(1)
    command = sys.argv[1]
    if command == "analyze":
        analyze(sys.argv[2])
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
PYEOF

# Run the analysis
cd /app/project
python3 cli.py analyze /app/project/matrices/
