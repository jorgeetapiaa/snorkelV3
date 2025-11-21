# tests/test_backends_jax.py
import pytest
try:
    import jax.numpy as jnp
    from uncprop.backends.jax_backend import JaxBackend
    JAX_AVAILABLE = True
except Exception:
    JAX_AVAILABLE = False


@pytest.mark.skipif(not JAX_AVAILABLE, reason="JAX not installed")
def test_jax_backend_jacobian():
    """
    Test that JaxBackend.jacobian correctly computes the Jacobian
        of a simple 2-dimensional vector-valued function.
    """
    be = JaxBackend()
    def f(x):
        return jnp.array([x[0] ** 2 + jnp.sin(x[1]), jnp.exp(x[1])])
    x0 = jnp.array([0.3, -0.1], dtype=jnp.float64)
    J = be.jacobian(f, x0)
    J_true = jnp.array([[2 * x0[0], jnp.cos(x0[1])], [0.0, jnp.exp(x0[1])]])
    assert jnp.allclose(J, J_true, atol=1e-6)


@pytest.mark.skipif(not JAX_AVAILABLE, reason="JAX not installed")
def test_jax_backend_vmap_batches():
    """
    Test that the JAX backend's vmap function correctly vectorizes operations across batches.
    """
    be = JaxBackend()
    def f(x):
        return x ** 2
    X = be.asarray([[1.0, 2.0], [3.0, 4.0]])
    Y = be.vmap(f)(X)
    assert Y.shape == X.shape