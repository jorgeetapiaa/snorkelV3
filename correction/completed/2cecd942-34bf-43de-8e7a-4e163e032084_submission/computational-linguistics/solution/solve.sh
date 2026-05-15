#!/bin/bash

set -euo pipefail

python3 - <<'PY'
import json
import math
from itertools import combinations
from pathlib import Path


def clamp_score(value: float) -> float:
    return max(0.1, min(3.0, value))


def fmt4(value: float) -> str:
    return f"{value:.4f}"


files = sorted(Path("/app").glob("lang_*.json"))
if not files:
    raise SystemExit("No linguistic data files found")

records = []
for processing_order, path in enumerate(files, start=1):
    data = json.loads(path.read_text(encoding="utf-8"))
    complexity = float(data["linguistic_metrics"]["complexity_score"])
    num_layers = int(data["transformer_config"]["num_layers"])
    base_attention = (complexity * num_layers) / 10
    attention_boost = 1.0 + math.log(base_attention) if base_attention > 1.0 else base_attention

    records.append(
        {
            "language_id": data["language_id"],
            "writing_system": data["writing_system"],
            "processing_order": processing_order,
            "weighted_morphological_complexity": complexity,
            "typological_penalty": 0.1,
            "final_morphological_score": clamp_score(complexity * 0.9),
            "base_attention": base_attention,
            "cross_lingual_attention_boost": attention_boost,
            "transfer_coefficient_sum": float(data["transfer_coefficients"]["outgoing"])
            + float(data["transfer_coefficients"]["incoming"]),
            "outgoing": float(data["transfer_coefficients"]["outgoing"]),
        }
    )

asymmetric_pairs = sum(
    1
    for left, right in combinations(records, 2)
    if abs(left["outgoing"] - right["outgoing"]) > 0.15
)
total_pairs = len(records) * (len(records) - 1) // 2
global_penalty_applied = total_pairs > 0 and asymmetric_pairs / total_pairs > 0.25
if global_penalty_applied:
    for record in records:
        record["final_morphological_score"] = clamp_score(record["final_morphological_score"] * 0.9)

consistency_violations = 0
writing_systems = sorted({record["writing_system"] for record in records})
for writing_system in writing_systems:
    group = [record for record in records if record["writing_system"] == writing_system]
    if len(group) <= 1:
        continue

    complexities = [record["weighted_morphological_complexity"] for record in group]
    mean = sum(complexities) / len(complexities)
    variance = sum((value - mean) ** 2 for value in complexities) / len(complexities)
    if variance > 0.2:
        consistency_violations += 1
        for record in group:
            record["final_morphological_score"] = clamp_score(record["final_morphological_score"] * 0.85)

triangular_violations = 0
for left, middle, right in combinations(records, 3):
    direct = abs(left["cross_lingual_attention_boost"] - right["cross_lingual_attention_boost"])
    via_middle = abs(left["cross_lingual_attention_boost"] - middle["cross_lingual_attention_boost"]) + abs(
        middle["cross_lingual_attention_boost"] - right["cross_lingual_attention_boost"]
    )
    if direct > via_middle + 0.001:
        triangular_violations += 1

mean_complexity = sum(record["weighted_morphological_complexity"] for record in records) / len(records)
attention_values = [record["cross_lingual_attention_boost"] for record in records]
attention_mean = sum(attention_values) / len(attention_values)
attention_variance = sum((value - attention_mean) ** 2 for value in attention_values) / len(attention_values)

ranked = sorted(
    records,
    key=lambda record: (
        -round(record["final_morphological_score"], 4),
        -round(record["cross_lingual_attention_boost"], 4),
        record["processing_order"],
    ),
)

json_lines = [
    "{",
    '  "summary": {',
    f'    "total_languages": {len(records)},',
    f'    "asymmetric_pairs": {asymmetric_pairs},',
    f'    "consistency_violations": {consistency_violations},',
    f'    "triangular_violations": {triangular_violations},',
    f'    "global_penalty_applied": {str(global_penalty_applied).lower()},',
    f'    "mean_morphological_complexity": {fmt4(mean_complexity)},',
    f'    "attention_variance": {fmt4(max(0.0, attention_variance))}',
    "  },",
    '  "results": [',
]

for index, record in enumerate(ranked, start=1):
    suffix = "," if index < len(ranked) else ""
    json_lines.extend(
        [
            "    {",
            f'      "rank": {index},',
            f'      "processing_order": {record["processing_order"]},',
            f'      "language_id": {json.dumps(record["language_id"])},',
            f'      "writing_system": {json.dumps(record["writing_system"])},',
            f'      "weighted_morphological_complexity": {fmt4(record["weighted_morphological_complexity"])},',
            f'      "typological_penalty": {fmt4(record["typological_penalty"])},',
            f'      "final_morphological_score": {fmt4(record["final_morphological_score"])},',
            f'      "base_attention": {fmt4(record["base_attention"])},',
            f'      "cross_lingual_attention_boost": {fmt4(record["cross_lingual_attention_boost"])},',
            f'      "transfer_coefficient_sum": {fmt4(record["transfer_coefficient_sum"])}',
            f"    }}{suffix}",
        ]
    )

json_lines.extend(["  ]", "}", ""])
Path("/app/linguistic_analysis.json").write_text("\n".join(json_lines), encoding="utf-8")

report_lines = [
    "ADVANCED COMPUTATIONAL LINGUISTICS ANALYSIS",
    "==========================================",
    "",
    "Constraint Validation Summary:",
    f"- Total Languages: {len(records)}",
    f"- Asymmetric Transfer Pairs: {asymmetric_pairs}",
    f"- Morphological Consistency Violations: {consistency_violations}",
    f"- Attention Triangular Inequality Violations: {triangular_violations}",
    f"- Global Penalty Applied: {'Yes' if global_penalty_applied else 'No'}",
    "",
    "Statistical Measures:",
    f"- Mean Morphological Complexity: {fmt4(mean_complexity)}",
    f"- Attention Score Variance: {fmt4(max(0.0, attention_variance))}",
    "",
    "Language Ranking (by Final Morphological Score):",
]

for index, record in enumerate(ranked, start=1):
    report_lines.append(
        f"{index}. {record['language_id']} (order: {record['processing_order']}, {record['writing_system']}) "
        f"- FMS: {fmt4(record['final_morphological_score'])}, "
        f"Attention: {fmt4(record['cross_lingual_attention_boost'])}, "
        f"Transfer: {fmt4(record['transfer_coefficient_sum'])}"
    )

Path("/app/linguistic_report.txt").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
PY
