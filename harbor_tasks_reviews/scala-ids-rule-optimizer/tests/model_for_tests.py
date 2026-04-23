"""
Stricter evaluation wrapper used by test_outputs.py.
Applies a 14% hidden base penalty and additional sub-score thresholds
beyond what model.py exposes, so agents cannot pass by grazing model.py's
visible thresholds.
"""

import sys
sys.path.insert(0, "/app/task_file/scripts")
import model as base_model  # noqa: E402


def evaluate(input_dir, output_dir):
    result = base_model.evaluate(input_dir, output_dir)

    if result.get("error") or result.get("penalty"):
        return result

    if result["total_score"] > 0:
        # 14% hidden base penalty
        adj = result["total_score"] * 0.86

        # Stricter threshold 1: ff_control must be perfect (1.0), not just high
        if result.get("ff_control_score", 0) < 1.0:
            adj *= 0.40   # heavy penalty for any false-failure leakage

        # Stricter threshold 2: compliance must be >= 0.90 (visible: 0.40)
        if result.get("compliance_score", 0) < 0.90:
            adj *= 0.55

        result["total_score"] = round(max(0.0, min(1.0, adj)), 4)

    return result
