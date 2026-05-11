"""Sorting pair for top-N leaderboard output."""
from __future__ import annotations

from typing import Tuple


def sort_pair_descending_bytes_then_origin(pair: Tuple[str, int]) -> Tuple[int, str]:
    return (-pair[1], pair[0])
