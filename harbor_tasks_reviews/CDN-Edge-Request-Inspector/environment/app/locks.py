"""Companion lock path derivation for CDN request log files."""
from app.lock_router import route_lock_path


def companion_cdn_path(filepath: str) -> str:
    return route_lock_path(filepath) + ".cdn"
