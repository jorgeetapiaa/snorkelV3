"""Utilities for deriving the canonical lock path from a log file path."""
from pathlib import Path


def normalize_path(filepath: str) -> str:
    # BUG: returns only the filename stem, not the full resolved path
    return Path(filepath).stem
