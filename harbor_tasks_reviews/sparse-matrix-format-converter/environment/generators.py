"""Matrix generation utilities for testing."""
import numpy as np
from scipy import sparse


def make_diagonal(n, seed=0):
    """Create a diagonal matrix."""
    rng = np.random.default_rng(seed)
    return sparse.diags([rng.uniform(1, 10, n)], [0], shape=(n, n), format='coo')


def make_random_sparse(m, n, density, seed=0):
    """Create a random sparse matrix."""
    return sparse.random(m, n, density=density, random_state=np.random.default_rng(seed), format='coo')


def make_block_diagonal(n, blocksize, seed=0):
    """Create a block-diagonal matrix."""
    rng = np.random.default_rng(seed)
    blocks = []
    for _ in range(n // blocksize):
        blocks.append(rng.uniform(1, 5, (blocksize, blocksize)))
    return sparse.block_diag(blocks, format='coo')
