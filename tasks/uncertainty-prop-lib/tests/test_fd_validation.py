# tests/test_fd_validation.py
import numpy as np
import pytest
from uncprop.jacobian import finite_diff_jacobian

def rand_affine(m=3, n=2, seed=0):
    rng = np.random.default_rng(seed)
    A = rng.normal(size=(m, n))
    b = rng.normal(size=(m,))
    def f(x):
        return A @ x + b
    return f, A

@pytest.mark.parametrize("m,n", [(1,1),(2,2),(3,2),(4,3)])
def test_fd_matches_exact(m, n):
    """
    Test that finite difference Jacobian matches the analytical Jacobian matrix.

    This test verifies the correctness of the finite_diff_jacobian function by
    comparing its output against the known analytical Jacobian matrix of a 
    randomly generated affine transformation.

    Parameters
    ----------
    m : int
        Number of output dimensions (rows of Jacobian matrix).
    n : int
        Number of input dimensions (columns of Jacobian matrix).

    Raises
    ------
    AssertionError
        If the finite difference Jacobian does not match the analytical Jacobian
        within the specified absolute tolerance of 1e-6.
    """
    f, A = rand_affine(m, n, seed=m*10+n)
    x0 = np.linspace(-1, 1, n)
    J_fd = finite_diff_jacobian(f, x0, eps=1e-6)
    assert np.allclose(J_fd, A, atol=1e-6)
