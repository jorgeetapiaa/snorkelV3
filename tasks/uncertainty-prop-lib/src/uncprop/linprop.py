import numpy as np
from typing import Callable, Literal


def linearized_propagate(
    f: Callable[[np.ndarray], np.ndarray],
    x_mean: np.ndarray,
    x_cov: np.ndarray,
    backend: Literal["numpy", "jax"] = "numpy",
):
    """
    Must return (y_mean, y_cov, J).

    Required by tests:
      - J equals affine A for affine f
      - y_mean = f(x_mean)
      - y_cov  = J @ x_cov @ J.T
      - raises Exception on dimension mismatch
      - supports backend="numpy" and backend="jax"
    """
    raise NotImplementedError
