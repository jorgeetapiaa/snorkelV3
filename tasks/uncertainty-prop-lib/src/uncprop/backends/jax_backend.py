from typing import Callable

# Tests import jax only if available
import jax.numpy as jnp


class JaxBackend:
    """
    Required by tests:

      xp = jnp
      asarray(x)
      dot(A, B)
      t(A)
      jacobian(f, x0)  # must use jax.jacfwd
      mvn(mean, cov, n, seed=None)
      vmap(f)
    """

    xp = jnp

    def asarray(self, x):
        raise NotImplementedError

    def dot(self, A, B):
        raise NotImplementedError

    def t(self, A):
        raise NotImplementedError

    def jacobian(self, f: Callable, x0):
        raise NotImplementedError

    def mvn(self, mean, cov, n: int, seed: int | None = None):
        raise NotImplementedError

    def vmap(self, f: Callable):
        raise NotImplementedError
