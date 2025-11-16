"""
Leaky service (buggy baseline).

This module simulates a workload that historically leaked memory by retaining
references to per-iteration payloads in an unbounded global list.

Public API (must be preserved):
  - run_workload(loops: int = 5000, payload_kb: int = 4) -> dict
  - get_cache_size() -> int
  - clear_cache() -> None
"""

from __future__ import annotations

from typing import List
import tracemalloc

# BUG: Unbounded global list retains references and grows without limit.
_LEAKY_HOLD: List[bytes] = []


def run_workload(loops: int = 5000, payload_kb: int = 4) -> dict:
    """
    Simulate work by repeatedly allocating small payloads.
    Returns a dict with:
      - peak_bytes: peak tracked memory during the run (tracemalloc)
      - cache_size: number of retained entries after the run
    """
    # Track Python allocations; this provides a deterministic peak metric.
    tracemalloc.start()
    try:
        for _ in range(loops):
            # Allocate a payload and retain it globally (leak).
            payload = bytes(payload_kb * 1024)
            _LEAKY_HOLD.append(payload)
        current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    return {
        "peak_bytes": int(peak),
        "cache_size": get_cache_size(),
    }


def get_cache_size() -> int:
    return len(_LEAKY_HOLD)


def clear_cache() -> None:
    _LEAKY_HOLD.clear()


