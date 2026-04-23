"""Utility helpers for array operations."""
import numpy as np


def argsort_pairs(primary, secondary):
    """Sort two arrays by primary key, then secondary key."""
    order = np.lexsort((secondary, primary))
    return order


def count_unique_blocks(rows, cols, blocksize):
    """Count unique block indices from COO coordinates."""
    br, bc = blocksize
    block_rows = rows // br
    block_cols = cols // bc
    pairs = set(zip(block_rows.tolist(), block_cols.tolist()))
    return len(pairs)


def pad_to_block_multiple(shape, blocksize):
    """Compute padded shape that is a multiple of blocksize."""
    br, bc = blocksize
    m = ((shape[0] + br - 1) // br) * br
    n = ((shape[1] + bc - 1) // bc) * bc
    return (m, n)
