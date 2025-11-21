

def monte_carlo_propagate(
    f,
    x_mean,
    x_cov,
    *,
    samples: int | None = None,
    num_samples: int | None = None,
    seed: int | None = None,
    backend: str | None = None,
):
    """
    Accepts both `samples` (used by tests)
    and `num_samples` (used by TB viability check).
    Exactly one must be provided.
    """
    raise NotImplementedError

