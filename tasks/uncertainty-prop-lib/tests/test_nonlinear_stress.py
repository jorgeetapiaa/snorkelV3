import numpy as np
import pytest

from uncprop.linprop import linearized_propagate
from uncprop.mcprop import monte_carlo_propagate

try:
    import jax.numpy as jnp  # noqa: F401
    JAX_AVAILABLE = True
except Exception:
    jnp = None  # type: ignore[assignment]
    JAX_AVAILABLE = False


def _xp_of(x):
    # Detect whether x is a JAX array by module name
    mod = type(x).__module__
    if JAX_AVAILABLE and mod.startswith("jax"):
        return jnp
    return np


def make_stress_function():
    rng = np.random.default_rng(7)
    A = rng.normal(size=(3, 4))
    B = rng.normal(size=(3, 4))
    C = rng.normal(size=(2, 4))
    d = rng.normal(size=(2,))

    def f(x):
        xp = _xp_of(x)
        Ax = xp.asarray(A)
        Bx = xp.asarray(B)
        Cx = xp.asarray(C)
        dx = xp.asarray(d)
        # A deliberately gnarly chain of operations with mixed linear and nonlinear parts
        u = xp.tanh(Ax @ x + 0.1)
        v = xp.sin(Bx @ (x**2) - 0.3)
        w = xp.log1p(xp.abs(Cx @ x))  # safe log
        z1 = xp.sum(u * v)  # scalar
        z2 = xp.sum(w) + xp.cos(x[0]) + dx[0] * x[1] + dx[1] * x[2]
        return xp.stack([z1, z2], axis=0)  # shape (2,)

    return f


def _inputs():
    x_mean = np.array([0.2, -0.5, 0.1, 0.3], dtype=float)
    # Make a well-conditioned covariance
    S = np.array([[0.3, 0.0, 0.05, -0.02],
                  [0.0, 0.4, 0.01, 0.03],
                  [0.05, 0.01, 0.25, 0.0],
                  [-0.02, 0.03, 0.0, 0.2]], dtype=float)
    # Symmetrize
    x_cov = 0.5 * (S + S.T)
    return x_mean, x_cov


@pytest.mark.skipif(not JAX_AVAILABLE, reason="JAX not installed")
def test_linearized_parity_stress():
    """
    For a nonlinear stress function, linearized outputs between NumPy (FD) and JAX
    (autodiff) should closely agree at x_mean.
    """
    f = make_stress_function()
    x_mean, x_cov = _inputs()

    y_mean_np, y_cov_np, J_np = linearized_propagate(f, x_mean, x_cov, backend="numpy")
    y_mean_jx, y_cov_jx, J_jx = linearized_propagate(f, x_mean, x_cov, backend="jax")

    # Allow a slightly looser tolerance due to finite-difference error accumulation
    assert np.allclose(y_mean_np, y_mean_jx, atol=1e-6)
    assert np.allclose(y_cov_np, y_cov_jx, atol=2e-5)
    assert np.allclose(J_np, J_jx, atol=2e-5)


@pytest.mark.skipif(not JAX_AVAILABLE, reason="JAX not installed")
def test_mc_parity_stress_seeded():
    """
    Seeded MC estimates should be close between NumPy and JAX for the stress function.
    """
    f = make_stress_function()
    x_mean, x_cov = _inputs()
    n = 6000
    seed = 123

    y_mean_np, y_cov_np = monte_carlo_propagate(f, x_mean, x_cov, samples=n, seed=seed, backend="numpy")
    y_mean_jx, y_cov_jx = monte_carlo_propagate(f, x_mean, x_cov, samples=n, seed=seed, backend="jax")

    assert np.allclose(y_mean_np, y_mean_jx, atol=7e-2)
    assert np.allclose(y_cov_np, y_cov_jx, atol=7e-2)

