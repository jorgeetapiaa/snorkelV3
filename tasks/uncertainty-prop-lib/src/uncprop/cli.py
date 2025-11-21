

def main(argv: list[str] | None = None) -> None:
    """
    CLI must:

      INPUT (stdin):
        {
          "backend": "numpy" | "jax",
          "mode": "linearized" | "mc",
          "model": {"module": str, "callable": str},
          "x_mean": [...],
          "x_cov": [...],
          "mc": {"samples": int, "seed": int}   # only for mc
        }

      OUTPUT (stdout):
        {
          "mode": "...",
          "y_mean": [...],
          "y_cov": [...],
          "jacobian": [...]   # ONLY for linearized
        }

      - No extra output to stdout.
      - Must load model via importlib.
      - Must dispatch to linearized_propagate or monte_carlo_propagate.
    """
    raise NotImplementedError
