import json
import math
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path


ANALYSIS_PATH = Path("/app/linguistic_analysis.json")
REPORT_PATH = Path("/app/linguistic_report.txt")
LANGUAGE_ID_RE = re.compile(r"^lang_\d{3}$")
VALID_WRITING_SYSTEMS = {
    "latin",
    "cyrillic",
    "arabic",
    "devanagari",
    "chinese",
    "japanese",
    "korean",
}


def load_analysis() -> dict:
    return json.loads(ANALYSIS_PATH.read_text(encoding="utf-8"))


def load_source_records() -> list[dict]:
    records = []
    for processing_order, path in enumerate(sorted(Path("/app").glob("lang_*.json")), start=1):
        data = json.loads(path.read_text(encoding="utf-8"))
        records.append(
            {
                "path": path,
                "language_id": data["language_id"],
                "writing_system": data["writing_system"],
                "complexity": float(data["linguistic_metrics"]["complexity_score"]),
                "num_layers": int(data["transformer_config"]["num_layers"]),
                "outgoing": float(data["transfer_coefficients"]["outgoing"]),
                "incoming": float(data["transfer_coefficients"]["incoming"]),
                "processing_order": processing_order,
            }
        )
    return records


def clamp_score(value: float) -> float:
    return max(0.1, min(3.0, value))


def attention_boost(record: dict) -> tuple[float, float]:
    base_attention = (record["complexity"] * record["num_layers"]) / 10
    if base_attention > 1.0:
        return base_attention, 1.0 + math.log(base_attention)
    return base_attention, base_attention


def asymmetric_pair_count(records: list[dict]) -> int:
    return sum(1 for left, right in combinations(records, 2) if abs(left["outgoing"] - right["outgoing"]) > 0.15)


def global_penalty_applies(records: list[dict]) -> bool:
    total_pairs = len(records) * (len(records) - 1) // 2
    return total_pairs > 0 and asymmetric_pair_count(records) / total_pairs > 0.25


def violating_writing_systems(records: list[dict]) -> set[str]:
    grouped = defaultdict(list)
    for record in records:
        grouped[record["writing_system"]].append(record["complexity"])

    violating = set()
    for writing_system, complexities in grouped.items():
        if len(complexities) <= 1:
            continue
        mean = sum(complexities) / len(complexities)
        variance = sum((value - mean) ** 2 for value in complexities) / len(complexities)
        if variance > 0.2:
            violating.add(writing_system)
    return violating


def expected_final_scores(records: list[dict]) -> dict[str, float]:
    scores = {record["language_id"]: clamp_score(record["complexity"] * 0.9) for record in records}
    if global_penalty_applies(records):
        scores = {language_id: clamp_score(score * 0.9) for language_id, score in scores.items()}

    violating = violating_writing_systems(records)
    for record in records:
        if record["writing_system"] in violating:
            scores[record["language_id"]] = clamp_score(scores[record["language_id"]] * 0.85)
    return scores


def triangular_violation_count(records: list[dict]) -> int:
    boosts = {record["language_id"]: attention_boost(record)[1] for record in records}
    violations = 0
    for left, middle, right in combinations(records, 3):
        direct = abs(boosts[left["language_id"]] - boosts[right["language_id"]])
        via_middle = abs(boosts[left["language_id"]] - boosts[middle["language_id"]]) + abs(
            boosts[middle["language_id"]] - boosts[right["language_id"]]
        )
        if direct > via_middle + 0.001:
            violations += 1
    return violations


def result_by_language() -> dict[str, dict]:
    return {result["language_id"]: result for result in load_analysis()["results"]}


def test_output_files_exist():
    """The analysis JSON and human-readable report should both be produced."""
    assert ANALYSIS_PATH.exists(), "linguistic_analysis.json must exist"
    assert REPORT_PATH.exists(), "linguistic_report.txt must exist"


def test_json_structure_valid():
    """The JSON output should contain the required summary and per-language fields."""
    data = load_analysis()

    assert "summary" in data, "JSON must contain 'summary' section"
    assert "results" in data, "JSON must contain 'results' section"

    required_summary = [
        "total_languages",
        "asymmetric_pairs",
        "consistency_violations",
        "triangular_violations",
        "global_penalty_applied",
        "mean_morphological_complexity",
        "attention_variance",
    ]
    for field in required_summary:
        assert field in data["summary"], f"Summary must contain '{field}'"

    required_fields = [
        "rank",
        "processing_order",
        "language_id",
        "writing_system",
        "weighted_morphological_complexity",
        "typological_penalty",
        "final_morphological_score",
        "base_attention",
        "cross_lingual_attention_boost",
        "transfer_coefficient_sum",
    ]
    assert isinstance(data["results"], list), "Results must be a list"
    for result in data["results"]:
        for field in required_fields:
            assert field in result, f"Each result must have '{field}'"


def test_generated_dataset_shape():
    """The pre-generated corpus should contain 5 to 12 valid language files."""
    records = load_source_records()

    assert 5 <= len(records) <= 12, "Generated language file count must be between 5 and 12"
    assert len({record["language_id"] for record in records}) == len(records), "Language IDs must be unique"
    for record in records:
        assert record["path"].name == f"{record['language_id']}.json"
        assert LANGUAGE_ID_RE.match(record["language_id"]), f"Invalid language ID: {record['language_id']}"
        assert record["writing_system"] in VALID_WRITING_SYSTEMS, f"Invalid writing system: {record['writing_system']}"


def test_morphological_calculations():
    """Weighted complexity, typological penalty, and final scores should match the required formulas."""
    records = load_source_records()
    results = result_by_language()
    expected_scores = expected_final_scores(records)

    assert set(results) == {record["language_id"] for record in records}
    for record in records:
        result = results[record["language_id"]]
        assert math.isclose(result["weighted_morphological_complexity"], record["complexity"], abs_tol=0.0001)
        assert math.isclose(result["typological_penalty"], 0.1, abs_tol=0.0001)
        assert math.isclose(
            result["final_morphological_score"],
            expected_scores[record["language_id"]],
            abs_tol=0.0001,
        ), f"Incorrect final morphological score for {record['language_id']}"


def test_boundary_conditions():
    """Final morphological scores should stay within the required [0.1, 3.0] range."""
    for result in load_analysis()["results"]:
        assert 0.1 <= result["final_morphological_score"] <= 3.0


def test_attention_formula_validation():
    """Base attention should be (complexity_score * num_layers) / 10."""
    results = result_by_language()

    for record in load_source_records():
        expected_base, _ = attention_boost(record)
        actual_attention = results[record["language_id"]]["base_attention"]
        assert math.isclose(actual_attention, expected_base, abs_tol=0.0001)


def test_attention_saturation():
    """Cross-lingual attention should use logarithmic saturation only above 1.0."""
    results = result_by_language()

    for record in load_source_records():
        _, expected_boost = attention_boost(record)
        result = results[record["language_id"]]
        assert result["base_attention"] >= 0
        assert math.isclose(result["cross_lingual_attention_boost"], expected_boost, abs_tol=0.0001)


def test_transfer_symmetry_validation():
    """Asymmetric transfer pairs and global penalty state should match the 15% tolerance rule."""
    records = load_source_records()
    summary = load_analysis()["summary"]

    assert summary["asymmetric_pairs"] == asymmetric_pair_count(records)
    assert summary["global_penalty_applied"] is global_penalty_applies(records)


def test_writing_system_consistency():
    """Writing-system consistency violations should count groups whose complexity variance exceeds 0.2."""
    records = load_source_records()
    summary = load_analysis()["summary"]

    assert summary["consistency_violations"] == len(violating_writing_systems(records))


def test_writing_system_variance_penalty():
    """Languages in violating writing-system groups should receive the consistency penalty."""
    records = load_source_records()
    expected_scores = expected_final_scores(records)
    results = result_by_language()

    assert violating_writing_systems(records), "Generated data should exercise the consistency penalty path"
    for record in records:
        assert math.isclose(
            results[record["language_id"]]["final_morphological_score"],
            expected_scores[record["language_id"]],
            abs_tol=0.0001,
        )


def test_triangular_inequality_validation():
    """Triangular inequality violations should be counted from the computed attention boosts."""
    records = load_source_records()
    summary = load_analysis()["summary"]

    assert summary["triangular_violations"] == triangular_violation_count(records)


def test_summary_statistics():
    """Summary mean complexity and attention variance should be derived from all source records."""
    records = load_source_records()
    summary = load_analysis()["summary"]
    boosts = [attention_boost(record)[1] for record in records]
    mean_complexity = sum(record["complexity"] for record in records) / len(records)
    attention_mean = sum(boosts) / len(boosts)
    attention_variance = sum((value - attention_mean) ** 2 for value in boosts) / len(boosts)

    assert math.isclose(summary["mean_morphological_complexity"], mean_complexity, abs_tol=0.0001)
    assert math.isclose(summary["attention_variance"], attention_variance, abs_tol=0.0001)


def test_deterministic_processing():
    """Processing order should follow deterministic filename-sorted input order."""
    results = result_by_language()

    for record in load_source_records():
        assert results[record["language_id"]]["processing_order"] == record["processing_order"]


def test_multi_stage_ranking():
    """Ranks should follow FMS descending, attention boost descending, then processing order ascending."""
    records = load_source_records()
    expected_scores = expected_final_scores(records)
    expected_order = sorted(
        records,
        key=lambda record: (
            -round(expected_scores[record["language_id"]], 4),
            -round(attention_boost(record)[1], 4),
            record["processing_order"],
        ),
    )
    actual_results = load_analysis()["results"]

    assert [result["rank"] for result in actual_results] == list(range(1, len(actual_results) + 1))
    assert [result["language_id"] for result in actual_results] == [
        record["language_id"] for record in expected_order
    ]


def test_decimal_precision():
    """All per-language floating-point JSON fields should be rendered with exactly four decimal places."""
    content = ANALYSIS_PATH.read_text(encoding="utf-8")
    data = json.loads(content)

    for result in data["results"]:
        for field in [
            "weighted_morphological_complexity",
            "typological_penalty",
            "final_morphological_score",
            "base_attention",
            "cross_lingual_attention_boost",
            "transfer_coefficient_sum",
        ]:
            formatted_value = f'"{field}": {result[field]:.4f}'
            assert formatted_value in content, f"Field {field} must be formatted with exactly 4 decimal places"


def test_summary_decimal_precision():
    """Summary floating-point JSON fields should be rendered with exactly four decimal places."""
    content = ANALYSIS_PATH.read_text(encoding="utf-8")
    summary = json.loads(content)["summary"]

    for field in ["mean_morphological_complexity", "attention_variance"]:
        formatted_value = f'"{field}": {summary[field]:.4f}'
        assert formatted_value in content, f"Summary field {field} must be formatted with exactly 4 decimal places"


def test_text_report_format():
    """The text report should include the required sections and summary values."""
    content = REPORT_PATH.read_text(encoding="utf-8")
    summary = load_analysis()["summary"]

    assert "ADVANCED COMPUTATIONAL LINGUISTICS ANALYSIS" in content
    assert "Constraint Validation Summary:" in content
    assert "Statistical Measures:" in content
    assert "Language Ranking (by Final Morphological Score):" in content
    assert f"Total Languages: {summary['total_languages']}" in content
    assert f"Asymmetric Transfer Pairs: {summary['asymmetric_pairs']}" in content
    assert f"Morphological Consistency Violations: {summary['consistency_violations']}" in content
    assert f"Mean Morphological Complexity: {summary['mean_morphological_complexity']:.4f}" in content
