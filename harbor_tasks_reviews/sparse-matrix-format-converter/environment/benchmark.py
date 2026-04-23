"""Benchmarking utilities for SpMV operations.

Complete this module and use it from cli.py.
"""


def benchmark_spmv(matrix, vector, n_runs=50):
    """Benchmark sparse matrix-vector multiply using scipy .dot().

    Args:
        matrix: scipy sparse matrix in any format
        vector: dense numpy array
        n_runs: number of repetitions

    Returns:
        Average wall-clock time in seconds.
    """
    raise NotImplementedError


def benchmark_sell_c_sigma_spmv(slice_starts, col_indices, values,
                                 slice_widths, C, x, nrows, n_runs=50):
    """Benchmark SpMV for SELL-C-sigma format.

    You must implement the SpMV kernel yourself — scipy has no SELL-C-sigma support.

    The kernel iterates over slices. For slice s with width W:
      base = slice_starts[s]
      for col_offset in range(W):
          for local_row in range(C):
              global_row = s * C + local_row
              if global_row >= nrows: break
              idx = base + col_offset * C + local_row
              c = col_indices[idx]
              if c >= 0:
                  y[global_row] += values[idx] * x[c]

    Args:
        slice_starts, col_indices, values, slice_widths, C: SELL-C-sigma arrays
        x: dense vector
        nrows: number of rows in the original matrix
        n_runs: number of repetitions

    Returns:
        Average wall-clock time in seconds.
    """
    raise NotImplementedError
