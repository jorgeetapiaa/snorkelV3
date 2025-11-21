import numpy as np
from typing import Callable


class NumpyBackend:
    """
    Required API from tests:

      xp = np
      asarray(x)
      dot(A, B)
      t(A)
      jacobian(f, x0)
      mvn(mean, cov, n, seed=None)
    """

    xp = np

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
