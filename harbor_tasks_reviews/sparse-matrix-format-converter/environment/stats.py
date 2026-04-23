"""Matrix statistics computation."""
import numpy as np


def compute_density(nnz, shape):
    """Compute matrix density as nnz / (rows * cols)."""
    return nnz / (shape[0] * shape[1])


def compute_nnz_per_row(rows, nrows):
    """Compute distribution of nonzeros per row."""
    counts = np.bincount(rows, minlength=nrows)
    return {
        'min': int(counts.min()),
        'max': int(counts.max()),
        'mean': float(counts.mean()),
        'std': float(counts.std()),
    }


def compute_nnz_per_col(cols, ncols):
    """Compute distribution of nonzeros per column."""
    counts = np.bincount(cols, minlength=ncols)
    return {
        'min': int(counts.min()),
        'max': int(counts.max()),
        'mean': float(counts.mean()),
        'std': float(counts.std()),
    }
