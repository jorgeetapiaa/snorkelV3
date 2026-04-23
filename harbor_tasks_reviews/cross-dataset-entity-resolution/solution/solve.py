import csv
import json
import re

A_PATH = "/root/data/customers_a.csv"
B_PATH = "/root/data/customers_b.csv"
OUT_PATH = "/app/entity_resolution.json"


def normalize_text(value):
    value = (value or "").lower()
    value = re.sub(r"[^a-z0-9 ]+", "", value)
    return re.sub(r"\s+", " ", value).strip()


def normalize_phone(value):
    digits = re.sub(r"\D+", "", value or "")
    if len(digits) > 10:
        digits = digits[-10:]
    return digits


def name_jaccard(name_a, name_b):
    a_tokens = set(normalize_text(name_a).split())
    b_tokens = set(normalize_text(name_b).split())
    union = a_tokens | b_tokens
    if not union:
        return 0.0
    return len(a_tokens & b_tokens) / len(union)


def load_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def score_pair(a_row, b_row):
    score = 0.0
    evidence = []

    a_email = (a_row.get("email") or "").strip().lower()
    b_email = (b_row.get("email") or "").strip().lower()
    if a_email and b_email and a_email == b_email:
        score += 5.0
        evidence.append("email_exact")

    a_phone = normalize_phone(a_row.get("phone", ""))
    b_phone = normalize_phone(b_row.get("phone", ""))
    if a_phone and b_phone and a_phone == b_phone:
        score += 3.0
        evidence.append("phone_exact")

    overlap = name_jaccard(a_row.get("name", ""), b_row.get("name", ""))
    if overlap > 0:
        score += 2.0 * overlap
        evidence.append("name_overlap")

    return score, sorted(evidence)


def main():
    a_rows = load_csv(A_PATH)
    b_rows = load_csv(B_PATH)
    b_by_id = {int(row["b_id"]): row for row in b_rows}

    matches = []
    used_b = set()

    for a_row in sorted(a_rows, key=lambda row: int(row["a_id"])):
        a_id = int(a_row["a_id"])
        best = None
        for b_id in sorted(b_by_id):
            score, evidence = score_pair(a_row, b_by_id[b_id])
            candidate = (score, -b_id, b_id, evidence)
            if best is None or candidate > best:
                best = candidate

        best_score, _, best_b_id, best_evidence = best
        if best_score >= 5.0 and best_b_id not in used_b:
            used_b.add(best_b_id)
            matches.append(
                {
                    "a_id": a_id,
                    "b_id": best_b_id,
                    "score": best_score,
                    "evidence": best_evidence,
                }
            )

    matched_a = {match["a_id"] for match in matches}
    matched_b = {match["b_id"] for match in matches}

    all_a = sorted(int(row["a_id"]) for row in a_rows)
    all_b = sorted(int(row["b_id"]) for row in b_rows)

    output = {
        "matches": sorted(matches, key=lambda item: item["a_id"]),
        "unmatched_a": [a_id for a_id in all_a if a_id not in matched_a],
        "unmatched_b": [b_id for b_id in all_b if b_id not in matched_b],
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)


if __name__ == "__main__":
    main()
