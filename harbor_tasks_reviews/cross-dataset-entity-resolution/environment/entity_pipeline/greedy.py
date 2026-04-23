from .scoring import score_pair


def choose_best(a_row: dict[str, str], b_rows: list[dict[str, str]]) -> tuple[int, float, list[str]]:
    best: tuple[float, int, int, list[str]] | None = None
    for b_row in b_rows:
        b_id = int(b_row["b_id"])
        score, evidence = score_pair(a_row, b_row)
        candidate = (score, -b_id, b_id, evidence)
        if best is None or candidate > best:
            best = candidate
    assert best is not None
    return best[2], best[0], best[3]

