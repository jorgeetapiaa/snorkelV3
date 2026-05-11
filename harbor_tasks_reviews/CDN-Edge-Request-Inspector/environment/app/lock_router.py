"""Route lock path requests through the canonicalizer."""
from app.lock_canonicalizer import canonical_lock_root


def route_lock_path(filepath: str) -> str:
    return canonical_lock_root(filepath)
