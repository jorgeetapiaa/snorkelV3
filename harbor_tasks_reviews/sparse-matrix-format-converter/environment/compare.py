"""Comparison utilities for verifying conversion correctness."""
import numpy as np


def matrices_equal(A, B, tol=1e-12):
    """Check if two sparse matrices are numerically equal."""
    if A.shape != B.shape:
        return False
    diff = abs(A - B)
    if hasattr(diff, 'nnz'):
        return diff.max() < tol if diff.nnz > 0 else True
    return np.max(np.abs(diff)) < tol
