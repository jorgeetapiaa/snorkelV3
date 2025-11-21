import numpy as np
from typing import Callable


def finite_diff_jacobian(
    f: Callable[[np.ndarray], np.ndarray],
    x0: np.ndarray,
    eps: float = 1e-6,
) -> np.ndarray:
    """
    Compute Jacobian J of shape (m, n) using central finite differences.

    Required by tests:
      - f(x0) returns shape (m,)
      - x0 has shape (n,)
    """
    raise NotImplementedError
