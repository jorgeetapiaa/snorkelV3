import numpy as np
import pytest

from uncprop.linprop import linearized_propagate
from uncprop.mcprop import monte_carlo_propagate

try:
    import jax  # noqa: F401
    JAX_AVAILABLE = True
except Exception:
    JAX_AVAILABLE = False


def _affine_f(A, b):
    def f(x):
        return A @ x + b
    return f


def _example_inputs():
    x_mean = np.array([0.2, -0.4], dtype=float)
    x_cov = np.array([[0.3, 0.05], [0.05, 0.4]], dtype=float)
    return x_mean, x_cov


@pytest.mark.skipif(not JAX_AVAILABLE, reason="JAX not installed")
def test_linearized_numpy_jax_parity_affine():
    """
    Linearized outputs must match between NumPy and JAX backends for the same f/x.
    """
    rng = np.random.default_rng(0)
    A = rng.normal(size=(2, 2))
    b = rng.normal(size=(2,))
    f = _affine_f(A, b)
    x_mean, x_cov = _example_inputs()

    y_mean_np, y_cov_np, J_np = linearized_propagate(f, x_mean, x_cov, backend="numpy")
    y_mean_jx, y_cov_jx, J_jx = linearized_propagate(f, x_mean, x_cov, backend="jax")

    assert np.allclose(y_mean_np, y_mean_jx, atol=1e-8)
    assert np.allclose(y_cov_np, y_cov_jx, atol=1e-8)
    assert np.allclose(J_np, J_jx, atol=1e-8)


@pytest.mark.skipif(not JAX_AVAILABLE, reason="JAX not installed")
def test_mc_numpy_jax_parity_seeded():
    """
    MC outputs should be close between backends when seeded and using many samples.
    """
    rng = np.random.default_rng(1)
    A = rng.normal(size=(2, 2))
    b = rng.normal(size=(2,))
    f = _affine_f(A, b)
    x_mean, x_cov = _example_inputs()

    n = 5000
    seed = 11
    y_mean_np, y_cov_np = monte_carlo_propagate(
        f, x_mean, x_cov, samples=n, seed=seed, backend="numpy"
    )
    y_mean_jx, y_cov_jx = monte_carlo_propagate(
        f, x_mean, x_cov, samples=n, seed=seed, backend="jax"
    )
    # MC is approximate: allow moderate tolerance
    assert np.allclose(y_mean_np, y_mean_jx, atol=5e-2)
    assert np.allclose(y_cov_np, y_cov_jx, atol=5e-2)


def test_mc_seed_determinism_numpy():
    """
    Same seed → identical outputs; different seeds → generally different outputs.
    """
    rng = np.random.default_rng(2)
    A = rng.normal(size=(2, 2))
    b = rng.normal(size=(2,))
    f = _affine_f(A, b)
    x_mean, x_cov = _example_inputs()

    y_mean1, y_cov1 = monte_carlo_propagate(
        f, x_mean, x_cov, samples=4000, seed=123, backend="numpy"
    )
    y_mean2, y_cov2 = monte_carlo_propagate(
        f, x_mean, x_cov, samples=4000, seed=123, backend="numpy"
    )
    assert np.allclose(y_mean1, y_mean2)
    assert np.allclose(y_cov1, y_cov2)

    y_mean3, y_cov3 = monte_carlo_propagate(
        f, x_mean, x_cov, samples=4000, seed=124, backend="numpy"
    )
    # Different seeds should typically change at least one element
    assert not (np.allclose(y_mean1, y_mean3) and np.allclose(y_cov1, y_cov3))


@pytest.mark.skipif(not JAX_AVAILABLE, reason="JAX not installed")
def test_mc_seed_determinism_jax():
    rng = np.random.default_rng(3)
    A = rng.normal(size=(2, 2))
    b = rng.normal(size=(2,))
    f = _affine_f(A, b)
    x_mean, x_cov = _example_inputs()

    y_mean1, y_cov1 = monte_carlo_propagate(
        f, x_mean, x_cov, samples=4000, seed=42, backend="jax"
    )
    y_mean2, y_cov2 = monte_carlo_propagate(
        f, x_mean, x_cov, samples=4000, seed=42, backend="jax"
    )
    assert np.allclose(y_mean1, y_mean2)
    assert np.allclose(y_cov1, y_cov2)
