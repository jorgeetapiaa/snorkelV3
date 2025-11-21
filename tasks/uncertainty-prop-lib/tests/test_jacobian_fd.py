# tests/test_jacobian_fd.py
import numpy as np
from uncprop.jacobian import finite_diff_jacobian


def test_fd_matches_affine_exact(rng):
    """
    Test that finite difference Jacobian computation matches exact Jacobian for affine functions.
    Parameters
    ----------
    rng : numpy.random.RandomState
        Random number generator for reproducible test data generation.

    Raises
    ------
    AssertionError
        If the computed Jacobian does not match the expected matrix A
        within the specified absolute tolerance (1e-6).
    """
    m, n = 3, 4
    A = rng.normal(size=(m, n))
    b = rng.normal(size=(m,))
    def f(x):
        return A @ x + b
    x0 = rng.normal(size=(n,))
    J = finite_diff_jacobian(f, x0)
    assert np.allclose(J, A, atol=1e-6)


def test_fd_converges_on_nonlinear():
    """
    Test that finite difference Jacobian approximation converges to the true Jacobian
    with decreasing step size on a nonlinear function.
    """
    def f(x):
        return np.array([np.sin(x[0]) + x[1] ** 2, np.exp(x[1])])
    x0 = np.array([0.3, -0.2])
    J1 = finite_diff_jacobian(f, x0, eps=1e-3)
    J2 = finite_diff_jacobian(f, x0, eps=1e-6)
    J_true = np.array([[np.cos(x0[0]), 2.0 * x0[1]], [0.0, np.exp(x0[1])]])
    assert np.linalg.norm(J2 - J_true) < np.linalg.norm(J1 - J_true)
    assert np.allclose(J2, J_true, atol=1e-5)