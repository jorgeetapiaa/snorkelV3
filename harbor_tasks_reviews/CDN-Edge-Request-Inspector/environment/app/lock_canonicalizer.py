"""Canonical lock root derivation."""
from app.lock_path_tools import normalize_path


def canonical_lock_root(filepath: str) -> str:
    return normalize_path(filepath)
