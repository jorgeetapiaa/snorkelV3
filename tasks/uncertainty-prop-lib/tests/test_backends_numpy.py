# tests/test_backends_numpy.py
import numpy as np
from uncprop.backends.numpy_backend import NumpyBackend
from uncprop.jacobian import finite_diff_jacobian


def test_numpy_backend_basic_ops():
    """
    Test basic operations of the NumpyBackend class.

    Verifies that the NumpyBackend correctly implements:
    - asarray: conversion of Python lists to numpy arrays
    - dot: matrix multiplication operation
    - t: matrix transpose operation
    """
    be = NumpyBackend()
    A = be.asarray([[1.0, 2.0], [3.0, 4.0]])
    B = be.asarray([[0.5], [1.5]])
    assert be.dot(A, B).shape == (2, 1)
    assert be.t(A).shape == (2, 2)


def test_numpy_backend_jacobian_matches_fd():
    """Test that NumpyBackend.jacobian matches a finite-difference Jacobian."""
    be = NumpyBackend()
    def f(x):
        return be.asarray([x[0] ** 2, be.xp.sin(x[1])])
    x0 = be.asarray([0.2, 0.3])
    J_be = be.jacobian(f, x0)
    J_fd = finite_diff_jacobian(lambda z: be.asarray(f(z)), x0)
    assert np.allclose(J_be, J_fd, atol=1e-6)


def test_numpy_backend_mvn_covariance():
    """Test that the NumpyBackend.mvn method generates samples with the correct covariance matrix."""
    be = NumpyBackend()
    mean = be.asarray([0.0, 0.0])
    cov = be.asarray([[1.0, 0.2], [0.2, 0.5]])
    X = be.mvn(mean, cov, n=20000, seed=99)
    X = be.asarray(X)
    S = (X - mean).T @ (X - mean) / (X.shape[0] - 1)
    assert np.allclose(S, cov, atol=5e-2)