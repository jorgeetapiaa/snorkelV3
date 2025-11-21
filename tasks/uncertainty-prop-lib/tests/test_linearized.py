# tests/test_linearized.py
import numpy as np
import pytest
from uncprop.linprop import linearized_propagate


def test_linearized_covariance_affine(affine_2x2, gaussian_2):
    """
    Test linearized covariance propagation for affine transformations.
    
    Verifies that the linearized propagation method correctly computes the Jacobian,
    mean, and covariance of an affine function applied to a Gaussian distribution.
    
    Args:
        affine_2x2: Tuple of (function, matrix A, vector b) representing an affine
                   transformation f(x) = Ax + b in 2D.
        gaussian_2: Tuple of (mean, covariance) representing a 2D Gaussian distribution.
    
    Assertions:
        - Jacobian matches the affine matrix A (within tolerance 1e-6).
        - Output mean equals the function applied to input mean.
        - Output covariance equals A @ input_cov @ A.T (affine covariance transformation).
    """
    f, A, b = affine_2x2
    x_mean, x_cov = gaussian_2
    y_mean, y_cov, J = linearized_propagate(f, x_mean, x_cov, backend="numpy")
    assert np.allclose(J, A, atol=1e-6)
    assert np.allclose(y_mean, f(x_mean))
    assert np.allclose(y_cov, A @ x_cov @ A.T)


def test_linearized_shape_and_type_errors():
    """
    Test that linearized_propagate raises an exception when given mismatched dimensions.

    This test verifies that the linearized_propagate function properly validates
    that the covariance matrix dimensions match the mean vector dimensions.
    Specifically, it checks that an exception is raised when:
    - x_mean has shape (2,)
    - x_cov has shape (3, 3) - a mismatch
    """
    def f(x):
        return x
    x_mean = np.array([0.0, 1.0])
    x_cov_bad = np.eye(3)
    with pytest.raises(Exception):
        linearized_propagate(f, x_mean, x_cov_bad)