"""CLI stub for inspecting Mixture-of-Experts routing statistics.

Implement a deterministic command-line entry point that seeds PyTorch, creates
synthetic inputs/masks, runs `MoETransformerBlock`, and prints per-expert token
counts together with the auxiliary load-balancing loss and the fraction of
assignments that were dropped because of capacity limits.
"""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    """Return an argument parser for the CLI."""

    parser = argparse.ArgumentParser(
        description="Inspect a Mixture-of-Experts Transformer block."
    )
    parser.add_argument("--version", action="version", version="0.0.0")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entrypoint expected by the tests."""

    _ = build_parser()
    # Replace this with logic that instantiates MoETransformerBlock and prints
    # utilization statistics once you implement the task.
    raise SystemExit("`moe_cli.py` is not implemented yet.")


if __name__ == "__main__":
    sys.exit(main())

