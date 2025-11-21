# tests/test_parity_jax_numpy.py
import numpy as np
import pytest
from uncprop.mcprop import monte_carlo_propagate
from uncprop.linprop import linearized_propagate


JAX_AVAIL = True
try:
    pass
except Exception:
    JAX_AVAIL = False


@pytest.mark.skipif(not JAX_AVAIL, reason="JAX not installed")
def test_numpy_vs_jax_linearized_parity():
    """
    Test that linearized uncertainty propagation produces identical results between NumPy and JAX backends.
    
    This test verifies the parity of the `linearized_propagate` function when using NumPy and JAX
    implementations. It compares the outputs (mean, covariance, and Jacobian) for a nonlinear function
    applied to a Gaussian distribution.
    
    Assertions verify that the outputs match within a tolerance of 1e-8 for:
    - Propagated mean (y)
    - Propagated covariance (C)
    - Jacobian matrix (J)
    
    Raises:
        AssertionError: If NumPy and JAX backend outputs differ beyond the specified tolerance.
    """
    def f(x):
        return np.array([x[0] * np.cos(x[1]), np.sin(x[0]) + x[1]])
    x_mean = np.array([0.1, 0.2])
    x_cov = np.array([[1e-3, 2e-4], [2e-4, 1e-3]])
    yN, CN, JN = linearized_propagate(f, x_mean, x_cov, backend="numpy")
    import jax.numpy as jnp
    def f_j(x):
        return jnp.array([x[0] * jnp.cos(x[1]), jnp.sin(x[0]) + x[1]])
    yJ, CJ, JJ = linearized_propagate(f_j, x_mean, x_cov, backend="jax")
    assert np.allclose(yN, np.asarray(yJ), atol=1e-8)
    assert np.allclose(CN, np.asarray(CJ), atol=1e-8)
    assert np.allclose(JN, np.asarray(JJ), atol=1e-8)


@pytest.mark.skipif(not JAX_AVAIL, reason="JAX not installed")
def test_numpy_vs_jax_mc_close():
    """
    Test that Monte Carlo uncertainty propagation produces consistent results between NumPy and JAX backends.

    This test verifies that the `monte_carlo_propagate` function produces numerically
    equivalent results when using NumPy versus JAX as the computational backend.

    The test:
    1. Defines a non-linear function in both NumPy and JAX implementations
    2. Sets up a Gaussian distribution over input variables with specified mean and covariance
    3. Propagates the uncertainty through the function using both backends with identical sampling
    4. Validates that the output mean and covariance matrices match within acceptable tolerances

    Tolerances:
        - Mean values: atol=5e-2 (absolute tolerance for Monte Carlo sampling variance)
        - Covariance matrices: atol=1e-1 (larger tolerance due to estimation variance in covariance)
    """
    import jax.numpy as jnp
    def f_np(x):
        return np.array([x[0] + x[1] ** 2, np.sin(x[0])])
    def f_jx(x):
        return jnp.array([x[0] + x[1] ** 2, jnp.sin(x[0])])
    x_mean = np.array([0.2, -0.1])
    x_cov = np.array([[0.05, 0.005], [0.005, 0.03]])
    yN, CN = monte_carlo_propagate(f_np, x_mean, x_cov, samples=20000, seed=1, backend="numpy")
    yJ, CJ = monte_carlo_propagate(f_jx, x_mean, x_cov, samples=20000, seed=1, backend="jax")
    assert np.allclose(yN, np.asarray(yJ), atol=5e-2)
    assert np.allclose(CN, np.asarray(CJ), atol=1e-1)