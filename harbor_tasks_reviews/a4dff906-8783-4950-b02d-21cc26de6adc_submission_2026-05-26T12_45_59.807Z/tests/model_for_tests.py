from __future__ import annotations

import sys
from pathlib import Path

TASK_FILE_CANDIDATES = [
    Path("/app/task_file"),
    Path(__file__).resolve().parents[1] / "environment" / "task_file",
]

for task_file in TASK_FILE_CANDIDATES:
    scripts_dir = task_file / "scripts"
    if scripts_dir.exists():
        sys.path.insert(0, str(scripts_dir))
        break

from model import evaluate as public_evaluate  # noqa: E402


def score_strict(input_dir: str | Path | None = None, output_dir: str | Path | None = None) -> dict:
    result = public_evaluate(input_dir=input_dir, output_dir=output_dir, verbose=False)
    if result.get("penalty") or result.get("error"):
        result["total_score_strict"] = 0.0
        return result

    strict = float(result["total_score"]) * 0.92
    if result["coverage_score"] < 0.92:
        strict -= (0.92 - result["coverage_score"]) * 0.25
    if result["quality_score"] < 0.78:
        strict -= (0.78 - result["quality_score"]) * 0.25
    if result["mode_spike_corr"] < 0.25:
        strict -= (0.25 - result["mode_spike_corr"]) * 0.10
    if result["balance_score"] < 0.70:
        strict *= 0.96

    result["total_score_strict"] = round(max(0.0, strict), 6)
    return result
