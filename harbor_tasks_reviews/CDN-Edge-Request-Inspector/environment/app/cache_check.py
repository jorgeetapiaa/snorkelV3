"""Cache status classification for CDN request records."""


def is_miss(cache_status: str) -> bool:
    # BUG: classifies STALE and BYPASS as misses — should be cache_status == "MISS"
    return cache_status != "HIT"
