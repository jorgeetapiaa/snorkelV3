"""Sparsity pattern analysis utilities.

These functions must be completed and called from cli.py.
Do not reimplement this logic inline in cli.py.
"""


def compute_bandwidth(rows, cols):
    """Compute maximum |row - col| over all nonzeros.

    Returns integer bandwidth. Returns 0 for empty matrices.
    """
    raise NotImplementedError


def compute_diagonal_dominance(rows, cols, nnz):
    """Compute fraction of nonzeros on the main diagonal.

    Returns float: count(row==col) / nnz. Returns 0.0 if nnz == 0.
    """
    raise NotImplementedError


def compute_block_coverage(rows, cols, nnz, blocksize):
    """Compute ratio of nnz to total element slots in occupied blocks.

    For each unique (row//br, col//bc) block, the block contributes br*bc slots.
    Coverage = nnz / (num_unique_blocks * br * bc).
    Returns 0.0 if no blocks.
    """
    raise NotImplementedError
