from .normalize import normalize_phone
from .tokens import jaccard, token_set


def score_pair(a: dict[str, str], b: dict[str, str]) -> tuple[float, list[str]]:
    score = 0.0
    evidence: list[str] = []
    if (a.get("email", "").strip().lower() and a.get("email", "").strip().lower() == b.get("email", "").strip().lower()):
        score += 5.0
        evidence.append("email_exact")
    if (normalize_phone(a.get("phone", "")) and normalize_phone(a.get("phone", "")) == normalize_phone(b.get("phone", ""))):
        score += 3.0
        evidence.append("phone_exact")
    overlap = jaccard(token_set(a.get("name", "")), token_set(b.get("name", "")))
    if overlap > 0:
        score += 2.0 * overlap
        evidence.append("name_overlap")
    return score, sorted(evidence)

