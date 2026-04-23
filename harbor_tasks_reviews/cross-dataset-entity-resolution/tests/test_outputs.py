"""Validate cross-dataset entity resolution output and scoring logic."""

import csv
import json
import os
import re
from pathlib import Path

import pytest

A_PATH = "/root/data/customers_a.csv"
B_PATH = "/root/data/customers_b.csv"
OUT_PATH = os.environ.get("ENTITY_RESOLUTION_OUTPUT", "/app/entity_resolution.json")


def _load_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _normalize_text(value):
    value = (value or "").lower()
    value = re.sub(r"[^a-z0-9 ]+", "", value)
    return re.sub(r"\s+", " ", value).strip()


def _normalize_phone(value):
    digits = re.sub(r"\D+", "", value or "")
    if len(digits) > 10:
        digits = digits[-10:]
    return digits


def _jaccard_name(name_a, name_b):
    a_tokens = set(_normalize_text(name_a).split())
    b_tokens = set(_normalize_text(name_b).split())
    union = a_tokens | b_tokens
    if not union:
        return 0.0
    return len(a_tokens & b_tokens) / len(union)


def _score(a_row, b_row):
    score = 0.0
    evidence = []

    a_email = (a_row.get("email") or "").strip().lower()
    b_email = (b_row.get("email") or "").strip().lower()
    if a_email and b_email and a_email == b_email:
        score += 5.0
        evidence.append("email_exact")

    a_phone = _normalize_phone(a_row.get("phone", ""))
    b_phone = _normalize_phone(b_row.get("phone", ""))
    if a_phone and b_phone and a_phone == b_phone:
        score += 3.0
        evidence.append("phone_exact")

    overlap = _jaccard_name(a_row.get("name", ""), b_row.get("name", ""))
    if overlap > 0:
        score += 2.0 * overlap
        evidence.append("name_overlap")

    return score, sorted(evidence)


def _expected():
    a_rows = sorted(_load_csv(A_PATH), key=lambda row: int(row["a_id"]))
    b_rows = sorted(_load_csv(B_PATH), key=lambda row: int(row["b_id"]))
    b_map = {int(row["b_id"]): row for row in b_rows}

    matches = []
    used_b = set()
    for a_row in a_rows:
        a_id = int(a_row["a_id"])
        best = None
        for b_id in sorted(b_map):
            score, evidence = _score(a_row, b_map[b_id])
            candidate = (score, -b_id, b_id, evidence)
            if best is None or candidate > best:
                best = candidate
        best_score, _, best_b_id, best_evidence = best
        if best_score >= 5.0 and best_b_id not in used_b:
            used_b.add(best_b_id)
            matches.append(
                {"a_id": a_id, "b_id": best_b_id, "score": best_score, "evidence": best_evidence}
            )

    matched_a = {m["a_id"] for m in matches}
    matched_b = {m["b_id"] for m in matches}
    all_a = [int(row["a_id"]) for row in a_rows]
    all_b = [int(row["b_id"]) for row in b_rows]
    return {
        "matches": matches,
        "unmatched_a": [a_id for a_id in all_a if a_id not in matched_a],
        "unmatched_b": [b_id for b_id in all_b if b_id not in matched_b],
    }


def _output():
    with open(OUT_PATH, encoding="utf-8") as f:
        return json.load(f)


def test_output_exists_and_schema_is_exact():
    """Output JSON must exist and expose only required top-level keys."""
    assert os.path.isfile(OUT_PATH)
    out = _output()
    assert set(out.keys()) == {"matches", "unmatched_a", "unmatched_b"}
    assert isinstance(out["matches"], list)
    assert isinstance(out["unmatched_a"], list)
    assert isinstance(out["unmatched_b"], list)


def test_match_schema_sorting_and_uniqueness():
    """Matches must be sorted by a_id and map each side to at most one partner."""
    matches = _output()["matches"]
    assert [m["a_id"] for m in matches] == sorted(m["a_id"] for m in matches)
    seen_a = set()
    seen_b = set()
    for match in matches:
        assert set(match.keys()) == {"a_id", "b_id", "score", "evidence"}
        assert isinstance(match["a_id"], int)
        assert isinstance(match["b_id"], int)
        assert isinstance(match["score"], (int, float))
        assert isinstance(match["evidence"], list)
        assert match["evidence"] == sorted(match["evidence"])
        assert all(item in {"email_exact", "phone_exact", "name_overlap"} for item in match["evidence"])
        assert match["a_id"] not in seen_a
        assert match["b_id"] not in seen_b
        seen_a.add(match["a_id"])
        seen_b.add(match["b_id"])


def test_scoring_and_matching_decisions_are_correct():
    """Accepted matches and scores must match independent recomputation."""
    out = _output()
    exp = _expected()

    assert len(out["matches"]) == len(exp["matches"])
    for got, want in zip(out["matches"], exp["matches"]):
        assert got["a_id"] == want["a_id"]
        assert got["b_id"] == want["b_id"]
        assert got["evidence"] == want["evidence"]
        assert got["score"] == pytest.approx(want["score"], abs=1e-9)

    assert out["unmatched_a"] == exp["unmatched_a"]
    assert out["unmatched_b"] == exp["unmatched_b"]
    for match in out["matches"]:
        assert match["score"] >= 5.0


def test_unmatched_lists_sorted_and_disjoint():
    """Unmatched lists must be sorted unique ids and disjoint from matched ids."""
    out = _output()
    unmatched_a = out["unmatched_a"]
    unmatched_b = out["unmatched_b"]
    assert unmatched_a == sorted(set(unmatched_a))
    assert unmatched_b == sorted(set(unmatched_b))
    matched_a = {m["a_id"] for m in out["matches"]}
    matched_b = {m["b_id"] for m in out["matches"]}
    assert not (matched_a & set(unmatched_a))
    assert not (matched_b & set(unmatched_b))


def test_nontrivial_resolution_outcome():
    """Dataset must produce both matched and unmatched entities."""
    out = _output()
    assert len(out["matches"]) >= 3
    assert len(out["unmatched_a"]) >= 1
    assert len(out["unmatched_b"]) >= 1


def test_no_extra_files_written_under_app():
    """Only /app/entity_resolution.json may be written under /app."""
    app_root = Path("/app")
    allowed = {Path(OUT_PATH).resolve()}
    regular_files = {path.resolve() for path in app_root.rglob("*") if path.is_file()}
    assert regular_files == allowed
