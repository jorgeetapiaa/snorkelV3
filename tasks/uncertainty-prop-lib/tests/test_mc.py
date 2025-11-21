# tests/test_mc.py
import numpy as np
import pytest
from uncprop.mcprop import monte_carlo_propagate


def test_mc_unbiased_affine(affine_2x2, gaussian_2):
    """
    Test that monte_carlo_propagate correctly computes mean and covariance for affine transformations.

    Args:
        affine_2x2: Fixture providing a 2x2 affine transformation (f, A, b)
        gaussian_2: Fixture providing a 2D Gaussian distribution (x_mean, x_cov)

    Assertions:
        - Propagated mean y_mean matches the true mean A @ x_mean + b (within 5e-2 tolerance)
        - Propagated covariance y_cov matches true covariance A @ x_cov @ A.T (within 5e-2 tolerance)

    Note:
        Uses 30000 samples with seed=7 for reproducibility and accuracy.
    """
    f, A, b = affine_2x2
    x_mean, x_cov = gaussian_2
    y_mean, y_cov = monte_carlo_propagate(f, x_mean, x_cov, samples=30000, seed=7)
    y_true = A @ x_mean + b
    cov_true = A @ x_cov @ A.T
    assert np.allclose(y_mean, y_true, atol=5e-2)
    assert np.allclose(y_cov, cov_true, atol=5e-2)


def test_mc_seed_reproducible(affine_2x2, gaussian_2):
    """
    Test that monte_carlo_propagate produces reproducible results with the same seed.

    Args:
        affine_2x2: A fixture providing a 2x2 affine function f and matrices A, b.
        gaussian_2: A fixture providing a 2D Gaussian distribution with mean and covariance.

    Asserts:
        - y1 and y2 (mean outputs) are numerically close.
        - C1 and C2 (covariance outputs) are numerically close.
    """
    f, A, b = affine_2x2
    x_mean, x_cov = gaussian_2
    y1, C1 = monte_carlo_propagate(f, x_mean, x_cov, samples=5000, seed=123)
    y2, C2 = monte_carlo_propagate(f, x_mean, x_cov, samples=5000, seed=123)
    assert np.allclose(y1, y2)
    assert np.allclose(C1, C2)


def test_mc_accepts_num_samples_alias(affine_2x2, gaussian_2):
    """
    Monte Carlo propagation must treat `num_samples` as an alias for `samples`.
    """
    f, _, _ = affine_2x2
    x_mean, x_cov = gaussian_2
    kwargs = dict(seed=321)
    y_samples, C_samples = monte_carlo_propagate(
        f, x_mean, x_cov, samples=4000, **kwargs
    )
    y_num, C_num = monte_carlo_propagate(
        f, x_mean, x_cov, num_samples=4000, **kwargs
    )
    assert np.allclose(y_samples, y_num)
    assert np.allclose(C_samples, C_num)


def test_mc_rejects_invalid_sample_args(gaussian_2):
    """
    Passing both or neither sample counts should raise a ValueError.
    """
    def f(x):
        return x
    x_mean, x_cov = gaussian_2
    with pytest.raises(ValueError):
        monte_carlo_propagate(f, x_mean, x_cov, samples=10, num_samples=5)
    with pytest.raises(ValueError):
        monte_carlo_propagate(f, x_mean, x_cov)
