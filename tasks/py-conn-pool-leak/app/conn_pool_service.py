"""
Connection pool service (buggy baseline).

This module simulates a database connection pool that historically leaked connections
by creating new connections on every request and storing them in an unbounded global list
without proper reuse or eviction.

Public API (must be preserved):
  - run_queries(num_requests: int = 1000, connections: int = 8) -> dict
  - get_pool_size() -> int
  - reset_pool() -> None
"""

from __future__ import annotations

from typing import List
import tracemalloc
import threading

# BUG: Unbounded global list retains connections and grows without limit.
_POOL: List[object] = []
_POOL_LOCK = threading.Lock()


class FakeConnection:
    """Simulated database connection object."""
    
    def __init__(self, conn_id: int):
        self.conn_id = conn_id
        # Simulate some connection state
        self.data = bytes(1024)  # 1KB per connection
    
    def __repr__(self):
        return f"FakeConnection(id={self.conn_id})"


def run_queries(num_requests: int = 1000, connections: int = 8) -> dict:
    """
    Simulate running database queries using a connection pool.
    
    Args:
        num_requests: Number of query requests to process
        connections: Number of concurrent connections to use
    
    Returns:
        dict with:
          - peak_bytes: peak tracked memory during the run (tracemalloc)
          - pool_size: current size of the connection pool
    """
    # Track Python allocations; this provides a deterministic peak metric.
    tracemalloc.start()
    try:
        for _ in range(num_requests):
            # BUG: Always create new connections instead of reusing from pool
            # BUG: Never evict or limit pool size
            with _POOL_LOCK:
                conn = FakeConnection(len(_POOL))
                _POOL.append(conn)
                # Simulate using the connection
                _ = conn.data
        current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    return {
        "peak_bytes": int(peak),
        "pool_size": get_pool_size(),
    }


def get_pool_size() -> int:
    """Returns the current number of connections in the pool."""
    with _POOL_LOCK:
        return len(_POOL)


def reset_pool() -> None:
    """Clears all connections from the pool."""
    with _POOL_LOCK:
        _POOL.clear()

