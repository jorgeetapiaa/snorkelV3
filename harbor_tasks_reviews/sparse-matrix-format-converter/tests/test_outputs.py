"""Tests for sparse matrix format converter benchmark suite."""
import json
import os
import sys
import numpy as np
from scipy.io import mmread
from scipy import sparse


REPORT_PATH = "/app/project/results/report.json"
MATRICES_DIR = "/app/project/matrices/"
CONVERT_MODULE = "/app/project/sparse_convert.py"
CLI_MODULE = "/app/project/cli.py"

EXPECTED_MATRICES = [
    "arrowhead_400.mtx",
    "banded_200.mtx",
    "block_diag_160.mtx",
    "irregular_500.mtx",
    "random_300x250.mtx",
    "skew_180.mtx",
    "symmetric_250.mtx",
    "tall_1000x50.mtx",
]

REQUIRED_FIELDS = [
    "nnz", "shape", "density", "bandwidth",
    "diagonal_dominance", "block_coverage_2x2", "block_coverage_4x4",
    "symmetry", "nnz_per_row_std",
    "spmv_times", "recommended_format",
]

SPMV_FORMATS = ["csr", "csc", "coo", "bsr_2x2", "bsr_4x4", "sell_c_sigma"]


def load_report():
    assert os.path.exists(REPORT_PATH), f"Report not found at {REPORT_PATH}"
    with open(REPORT_PATH) as f:
        return json.load(f)


def expand_symmetric(mat, symmetry):
    """Load and normalize — mmread already expands symmetric/skew/hermitian."""
    mat = mat.tocoo()
    mat.sum_duplicates()
    return mat


def get_symmetry(filepath):
    """Read symmetry from .mtx header."""
    with open(filepath) as f:
        header = f.readline().strip()
    parts = header.split()
    return parts[4] if len(parts) > 4 else "general"


def load_expanded(name):
    """Load matrix (mmread auto-expands symmetry)."""
    path = os.path.join(MATRICES_DIR, name)
    mat = mmread(path)
    if not sparse.issparse(mat):
        mat = sparse.coo_matrix(mat)
    sym = get_symmetry(path)
    return expand_symmetric(mat, sym), sym


# ─── Basic report structure tests ───

def test_report_exists():
    assert os.path.exists(REPORT_PATH), "report.json not found"


def test_report_has_all_matrices():
    report = load_report()
    for name in EXPECTED_MATRICES:
        assert name in report, f"Missing matrix entry: {name}"


def test_report_fields_present():
    report = load_report()
    for name in EXPECTED_MATRICES:
        entry = report[name]
        for field in REQUIRED_FIELDS:
            assert field in entry, f"{name} missing field: {field}"


def test_report_only_contains_mtx_files():
    report = load_report()
    mtx_files = [f for f in os.listdir(MATRICES_DIR) if f.endswith(".mtx")]
    for key in report:
        assert key in mtx_files, f"Unexpected entry in report: {key}"
    assert len(report) == len(mtx_files)


# ─── SpMV format tests ───

def test_spmv_times_all_formats():
    report = load_report()
    for name in EXPECTED_MATRICES:
        times = report[name]["spmv_times"]
        for fmt in SPMV_FORMATS:
            assert fmt in times, f"{name} missing spmv format: {fmt}"
            assert isinstance(times[fmt], (int, float)), f"{name} spmv time for {fmt} not numeric"
            assert times[fmt] > 0, f"{name} spmv time for {fmt} must be positive"


def test_recommended_format_valid():
    report = load_report()
    for name in EXPECTED_MATRICES:
        entry = report[name]
        rec = entry["recommended_format"]
        assert rec in SPMV_FORMATS, f"{name} recommended_format '{rec}' not valid"
        times = entry["spmv_times"]
        best = min(times, key=times.get)
        assert rec == best, f"{name}: recommended_format '{rec}' != fastest '{best}'"


# ─── Correctness of metrics (with symmetry expansion) ───

def test_nnz_correct():
    report = load_report()
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        assert report[name]["nnz"] == mat.nnz, (
            f"{name}: nnz {report[name]['nnz']} != {mat.nnz}"
        )


def test_shape_correct():
    report = load_report()
    for name in EXPECTED_MATRICES:
        mat = mmread(os.path.join(MATRICES_DIR, name))
        expected = list(mat.shape)
        assert report[name]["shape"] == expected, (
            f"{name}: shape {report[name]['shape']} != {expected}"
        )


def test_density_correct():
    report = load_report()
    for name in EXPECTED_MATRICES:
        entry = report[name]
        expected = round(entry["nnz"] / (entry["shape"][0] * entry["shape"][1]), 8)
        assert abs(entry["density"] - expected) < 1e-7, (
            f"{name}: density {entry['density']} != {expected}"
        )


def test_bandwidth_correct():
    report = load_report()
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        if mat.nnz > 0:
            expected_bw = int(np.max(np.abs(
                mat.row.astype(np.int64) - mat.col.astype(np.int64)
            )))
        else:
            expected_bw = 0
        assert report[name]["bandwidth"] == expected_bw, (
            f"{name}: bandwidth {report[name]['bandwidth']} != {expected_bw}"
        )


def test_diagonal_dominance_correct():
    report = load_report()
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        diag_count = int(np.sum(mat.row == mat.col))
        expected = round(diag_count / mat.nnz, 8) if mat.nnz > 0 else 0.0
        assert abs(report[name]["diagonal_dominance"] - expected) < 1e-6, (
            f"{name}: diagonal_dominance {report[name]['diagonal_dominance']} != {expected}"
        )


def test_symmetry_field_correct():
    report = load_report()
    for name in EXPECTED_MATRICES:
        path = os.path.join(MATRICES_DIR, name)
        expected_sym = get_symmetry(path)
        assert report[name]["symmetry"] == expected_sym, (
            f"{name}: symmetry '{report[name]['symmetry']}' != '{expected_sym}'"
        )


def test_symmetric_matrix_nnz_expanded():
    """Symmetric matrix must have nnz reflecting full expansion (lower+upper).
    The stored nnz in the file header is lower-triangular only; the report must
    contain the fully expanded count."""
    report = load_report()
    path = os.path.join(MATRICES_DIR, "symmetric_250.mtx")
    # Read stored nnz from the file header (before expansion)
    with open(path) as f:
        line = f.readline()
        while line.startswith('%'):
            line = f.readline()
        stored_nnz = int(line.strip().split()[2])
    reported_nnz = report["symmetric_250.mtx"]["nnz"]
    # Reported nnz must be larger than stored (off-diag entries are mirrored)
    assert reported_nnz > stored_nnz, (
        f"Symmetric matrix nnz not expanded: reported={reported_nnz}, stored={stored_nnz}"
    )
    # Verify against mmread's expansion
    expanded_mat, _ = load_expanded("symmetric_250.mtx")
    assert reported_nnz == expanded_mat.nnz


def test_skew_symmetric_expansion():
    """Skew-symmetric matrix: off-diagonal (i,j,v) must produce (j,i,-v)."""
    report = load_report()
    mat, _ = load_expanded("skew_180.mtx")
    mat = mat.tocoo()
    # Verify anti-symmetry: A[i,j] == -A[j,i] for all entries
    dense = mat.toarray()
    diff = dense + dense.T
    assert np.allclose(diff, 0, atol=1e-12), "Skew-symmetric expansion incorrect"
    assert report["skew_180.mtx"]["nnz"] == mat.nnz


def test_nnz_per_row_std():
    """Verify nnz_per_row_std is computed correctly."""
    report = load_report()
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        counts = np.bincount(mat.row, minlength=mat.shape[0])
        expected = round(float(counts.std()), 8)
        assert abs(report[name]["nnz_per_row_std"] - expected) < 1e-6, (
            f"{name}: nnz_per_row_std {report[name]['nnz_per_row_std']} != {expected}"
        )


# ─── Block coverage tests ───

def test_block_coverage_values_reasonable():
    report = load_report()
    for name in EXPECTED_MATRICES:
        entry = report[name]
        for key in ["block_coverage_2x2", "block_coverage_4x4"]:
            val = entry[key]
            assert 0.0 <= val <= 1.0, f"{name}: {key}={val} out of [0,1]"


def test_block_coverage_correct():
    """Verify block coverage computation against reference."""
    report = load_report()
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        for bs, key in [((2, 2), "block_coverage_2x2"), ((4, 4), "block_coverage_4x4")]:
            br, bc = bs
            block_r = mat.row // br
            block_c = mat.col // bc
            unique_blocks = len(set(zip(block_r.tolist(), block_c.tolist())))
            total_slots = unique_blocks * br * bc
            expected = round(mat.nnz / total_slots, 8) if total_slots > 0 else 0.0
            assert abs(report[name][key] - expected) < 1e-6, (
                f"{name}: {key} {report[name][key]} != {expected}"
            )


def test_block_diag_has_high_4x4_coverage():
    report = load_report()
    entry = report["block_diag_160.mtx"]
    assert entry["block_coverage_4x4"] > 0.3


def test_banded_has_high_diagonal_dominance():
    report = load_report()
    entry = report["banded_200.mtx"]
    assert entry["diagonal_dominance"] > 0.3


def test_arrowhead_has_large_bandwidth():
    report = load_report()
    entry = report["arrowhead_400.mtx"]
    assert entry["bandwidth"] >= 300


# ─── Custom conversion correctness ───

def test_custom_csr_conversion_correctness():
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_csr
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        mat.sum_duplicates()
        indptr, indices, data = coo_to_csr(
            mat.row.copy(), mat.col.copy(), mat.data.copy(), mat.shape
        )
        result = sparse.csr_matrix(
            (np.asarray(data), np.asarray(indices), np.asarray(indptr)),
            shape=mat.shape
        )
        ref = mat.tocsr()
        diff = abs(result - ref)
        assert diff.nnz == 0 or diff.max() < 1e-12, (
            f"{name}: CSR conversion mismatch"
        )


def test_custom_csc_conversion_correctness():
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_csc
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        mat.sum_duplicates()
        indptr, indices, data = coo_to_csc(
            mat.row.copy(), mat.col.copy(), mat.data.copy(), mat.shape
        )
        result = sparse.csc_matrix(
            (np.asarray(data), np.asarray(indices), np.asarray(indptr)),
            shape=mat.shape
        )
        ref = mat.tocsc()
        diff = abs(result - ref)
        assert diff.nnz == 0 or diff.max() < 1e-12, (
            f"{name}: CSC conversion mismatch"
        )


def test_custom_bsr_conversion_preserves_values():
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_bsr
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        mat.sum_duplicates()
        for bs in [(2, 2), (4, 4)]:
            indptr, indices, data = coo_to_bsr(
                mat.row.copy(), mat.col.copy(), mat.data.copy(), mat.shape, bs
            )
            br, bc = bs
            padded = (
                ((mat.shape[0] + br - 1) // br) * br,
                ((mat.shape[1] + bc - 1) // bc) * bc,
            )
            bsr_mat = sparse.bsr_matrix(
                (np.asarray(data), np.asarray(indices), np.asarray(indptr)),
                shape=padded,
            )
            dense_bsr = bsr_mat.toarray()[:mat.shape[0], :mat.shape[1]]
            dense_orig = mat.toarray()
            assert np.allclose(dense_bsr, dense_orig, atol=1e-12), (
                f"{name}: BSR {bs} conversion mismatch"
            )


# ─── SELL-C-sigma tests ───

def test_sell_c_sigma_conversion_exists():
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_sell_c_sigma
    assert callable(coo_to_sell_c_sigma)


def test_sell_c_sigma_spmv_correctness():
    """Verify SELL-C-sigma SpMV produces correct results against dense matvec."""
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_sell_c_sigma
    rng = np.random.default_rng(99)
    for name in EXPECTED_MATRICES:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        mat.sum_duplicates()
        slice_starts, col_indices, values, slice_widths, C = coo_to_sell_c_sigma(
            mat.row.copy(), mat.col.copy(), mat.data.copy(), mat.shape, C=4, sigma=1
        )
        col_indices = np.asarray(col_indices)
        values = np.asarray(values)
        slice_starts = np.asarray(slice_starts)
        slice_widths = np.asarray(slice_widths)
        x = rng.standard_normal(mat.shape[1])
        # Manual SELL-C-sigma SpMV
        y = np.zeros(mat.shape[0])
        num_slices = len(slice_widths)
        for s in range(num_slices):
            W = slice_widths[s]
            base = slice_starts[s]
            for col_off in range(W):
                for lr in range(C):
                    gr = s * C + lr
                    if gr >= mat.shape[0]:
                        break
                    idx = base + col_off * C + lr
                    c = col_indices[idx]
                    if c >= 0:
                        y[gr] += values[idx] * x[c]
        y_ref = mat.toarray() @ x
        assert np.allclose(y, y_ref, atol=1e-10), (
            f"{name}: SELL-C-sigma SpMV mismatch, max diff={np.max(np.abs(y - y_ref))}"
        )


def test_sell_c_sigma_slice_starts_consistent():
    """Verify slice_starts array is consistent with slice_widths."""
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_sell_c_sigma
    for name in ["banded_200.mtx", "irregular_500.mtx"]:
        mat, _ = load_expanded(name)
        mat = mat.tocoo()
        mat.sum_duplicates()
        slice_starts, col_indices, values, slice_widths, C = coo_to_sell_c_sigma(
            mat.row.copy(), mat.col.copy(), mat.data.copy(), mat.shape, C=4, sigma=1
        )
        slice_starts = np.asarray(slice_starts)
        slice_widths = np.asarray(slice_widths)
        # Verify: slice_starts[s+1] - slice_starts[s] == C * slice_widths[s]
        for s in range(len(slice_widths)):
            expected_size = C * slice_widths[s]
            actual_size = slice_starts[s + 1] - slice_starts[s]
            assert actual_size == expected_size, (
                f"{name} slice {s}: size {actual_size} != C*W = {expected_size}"
            )


def test_sell_c_sigma_padding_uses_minus_one():
    """Verify padding positions in col_indices use -1."""
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_sell_c_sigma
    mat, _ = load_expanded("irregular_500.mtx")
    mat = mat.tocoo()
    mat.sum_duplicates()
    slice_starts, col_indices, values, slice_widths, C = coo_to_sell_c_sigma(
        mat.row.copy(), mat.col.copy(), mat.data.copy(), mat.shape, C=4, sigma=1
    )
    col_indices = np.asarray(col_indices)
    values = np.asarray(values)
    # Check that padding entries have col_index == -1 and value == 0.0
    pad_mask = col_indices == -1
    assert pad_mask.any(), "Expected some padding in irregular matrix"
    assert np.all(values[pad_mask] == 0.0), "Padding values must be 0.0"


def test_sell_c_sigma_column_major_layout():
    """Verify data is stored in column-major order within each slice."""
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_sell_c_sigma
    # Use banded matrix — predictable structure
    mat, _ = load_expanded("banded_200.mtx")
    mat = mat.tocoo()
    mat.sum_duplicates()
    slice_starts, col_indices, values, slice_widths, C = coo_to_sell_c_sigma(
        mat.row.copy(), mat.col.copy(), mat.data.copy(), mat.shape, C=4, sigma=1
    )
    col_indices = np.asarray(col_indices)
    values = np.asarray(values)
    slice_starts = np.asarray(slice_starts)
    slice_widths = np.asarray(slice_widths)
    # Reconstruct per-row entries and verify against COO
    mat_csr = mat.tocsr()
    num_slices = len(slice_widths)
    for s in range(min(num_slices, 5)):  # check first 5 slices
        W = slice_widths[s]
        base = slice_starts[s]
        for lr in range(C):
            gr = s * C + lr
            if gr >= mat.shape[0]:
                break
            # Collect non-padding entries for this row from SELL
            sell_cols = []
            sell_vals = []
            for col_off in range(W):
                idx = base + col_off * C + lr
                c = col_indices[idx]
                if c >= 0:
                    sell_cols.append(c)
                    sell_vals.append(values[idx])
            # Compare with CSR row
            row_start = mat_csr.indptr[gr]
            row_end = mat_csr.indptr[gr + 1]
            csr_cols = sorted(mat_csr.indices[row_start:row_end].tolist())
            sell_cols_sorted = sorted(sell_cols)
            assert sell_cols_sorted == csr_cols, (
                f"Row {gr}: SELL cols {sell_cols_sorted} != CSR cols {csr_cols}"
            )


# ─── Source code constraint tests ───

def test_no_scipy_shortcut_in_convert():
    with open(CONVERT_MODULE) as f:
        source = f.read()
    for method in [".tocsr(", ".tocsc(", ".tocoo(", ".tobsr("]:
        assert method not in source, (
            f"sparse_convert.py must not use {method}"
        )


def test_cli_does_not_use_scipy_conversion_shortcuts():
    with open(CLI_MODULE) as f:
        source = f.read()
    for method in [".tocsr(", ".tocsc(", ".tobsr("]:
        assert method not in source, (
            f"cli.py must not use {method}"
        )


def test_cli_uses_custom_conversion_routines():
    with open(CLI_MODULE) as f:
        source = f.read()
    for func in ["coo_to_csr", "coo_to_csc", "coo_to_bsr", "coo_to_sell_c_sigma"]:
        assert func in source, (
            f"cli.py must use {func} from sparse_convert.py"
        )


def test_cli_uses_analysis_module():
    """cli.py must import and use functions from analysis.py."""
    with open(CLI_MODULE) as f:
        source = f.read()
    for func in ["compute_bandwidth", "compute_diagonal_dominance", "compute_block_coverage"]:
        assert func in source, f"cli.py must use {func} from analysis.py"


def test_cli_uses_benchmark_module():
    """cli.py must import and use functions from benchmark.py."""
    with open(CLI_MODULE) as f:
        source = f.read()
    assert "benchmark_spmv" in source, "cli.py must use benchmark_spmv from benchmark.py"
    assert "benchmark_sell_c_sigma_spmv" in source, "cli.py must use benchmark_sell_c_sigma_spmv from benchmark.py"


def test_cli_uses_stats_module():
    """cli.py must import and use compute_nnz_per_row from stats.py."""
    with open(CLI_MODULE) as f:
        source = f.read()
    assert "compute_nnz_per_row" in source, "cli.py must use compute_nnz_per_row from stats.py"


def test_cli_uses_mm_parser():
    """cli.py must use parse_mm_header from mm_parser.py."""
    with open(CLI_MODULE) as f:
        source = f.read()
    assert "parse_mm_header" in source, "cli.py must use parse_mm_header from mm_parser.py"


def test_no_scipy_shortcut_coo():
    with open(CONVERT_MODULE) as f:
        source = f.read()
    for pattern in ["scipy.sparse", "from scipy"]:
        lines = [ln for ln in source.split("\n") if pattern in ln and "import" in ln]
        for ln in lines:
            assert "tocsr" not in ln and "tocsc" not in ln and "tobsr" not in ln, (
                f"sparse_convert.py imports scipy conversion: {ln}"
            )


def test_spmv_timing_uses_seed_42():
    import re
    with open(CLI_MODULE) as f:
        source = f.read()
    assert re.search(
        r'seed\s*=\s*42\b|default_rng\s*\(\s*42\s*\)|RandomState\s*\(\s*42\s*\)|\.seed\s*\(\s*42\s*\)',
        source,
    ), "cli.py must use seed 42"
    assert re.search(
        r'\bn_runs\s*=\s*50\b|num_runs\s*=\s*50\b|range\s*\(\s*50\s*\)|nruns\s*=\s*50\b|runs\s*=\s*50\b',
        source,
    ), "cli.py must average SpMV over 50 runs"


# ─── Precision tests ───

def test_float_precision():
    report = load_report()
    for name in EXPECTED_MATRICES:
        entry = report[name]
        for key in ["density", "diagonal_dominance", "block_coverage_2x2",
                     "block_coverage_4x4", "nnz_per_row_std"]:
            val = entry[key]
            rounded = round(val, 8)
            assert val == rounded, (
                f"{name}: {key}={val} not rounded to 8 decimal places"
            )


def test_spmv_times_rounded():
    report = load_report()
    for name in EXPECTED_MATRICES:
        times = report[name]["spmv_times"]
        for fmt, val in times.items():
            rounded = round(val, 8)
            assert val == rounded, (
                f"{name}: spmv_times[{fmt}]={val} not rounded to 8 decimal places"
            )


# ─── Determinism test ───

def test_deterministic_metrics():
    report1 = load_report()
    import subprocess as sp
    sp.run(
        ["python3", "/app/project/cli.py", "analyze", MATRICES_DIR],
        check=True,
        cwd="/app/project",
    )
    report2 = load_report()
    for name in EXPECTED_MATRICES:
        for key in ["nnz", "shape", "density", "bandwidth", "diagonal_dominance",
                     "block_coverage_2x2", "block_coverage_4x4", "symmetry",
                     "nnz_per_row_std"]:
            assert report1[name][key] == report2[name][key], (
                f"{name}: {key} changed between runs"
            )


# ─── Irregular matrix specific tests ───

def test_irregular_matrix_empty_rows_handled():
    """Irregular matrix has empty rows (100-199). Verify nnz_per_row_std reflects this."""
    report = load_report()
    entry = report["irregular_500.mtx"]
    # With rows 100-199 empty and rows 0-9 very dense, std should be high
    assert entry["nnz_per_row_std"] > 5.0, (
        f"irregular_500 nnz_per_row_std should be high, got {entry['nnz_per_row_std']}"
    )


def test_sell_c_sigma_handles_empty_rows():
    """SELL-C-sigma must handle slices where some rows have zero nonzeros."""
    sys.path.insert(0, "/app/project")
    from sparse_convert import coo_to_sell_c_sigma
    mat, _ = load_expanded("irregular_500.mtx")
    mat = mat.tocoo()
    mat.sum_duplicates()
    slice_starts, col_indices, values, slice_widths, C = coo_to_sell_c_sigma(
        mat.row.copy(), mat.col.copy(), mat.data.copy(), mat.shape, C=4, sigma=1
    )
    slice_widths = np.asarray(slice_widths)
    # Slices covering rows 100-199 (slices 25-49) should have width 0
    for s in range(25, 50):
        assert slice_widths[s] == 0, (
            f"Slice {s} (rows {s*4}-{s*4+3}) should have width 0, got {slice_widths[s]}"
        )
