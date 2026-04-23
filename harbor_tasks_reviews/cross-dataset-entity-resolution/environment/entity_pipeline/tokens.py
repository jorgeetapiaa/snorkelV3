from .normalize import normalize_name


def token_set(name: str) -> set[str]:
    normalized = normalize_name(name)
    return set(normalized.split()) if normalized else set()


def jaccard(left: set[str], right: set[str]) -> float:
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)

