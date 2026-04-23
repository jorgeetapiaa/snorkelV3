"""I/O utilities for Matrix Market files."""
from scipy.io import mmread


def load_matrix_market(filepath):
    """Load a Matrix Market file and return COO matrix."""
    return mmread(filepath)
