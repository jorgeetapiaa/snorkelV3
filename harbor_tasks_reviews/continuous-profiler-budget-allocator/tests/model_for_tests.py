"""Stricter evaluation wrapper for test scoring.

Applies hidden penalties beyond what model.py exposes, ensuring agents
must build in meaningful margin to pass the test thresholds.
"""
import sys

sys.path.insert(0, "/tests")
sys.path.insert(0, "/app/task_file/scripts")
from model import evaluate as base_evaluate


def evaluate(input_dir, output_dir):
    result = base_evaluate(input_dir, output_dir)
    if result.get("error") or result.get("penalty"):
        return result
    if result["total_score"] <= 0:
        return result

    adj = result["total_score"] * 0.92  # 8% hidden base penalty (was 6%)

    # Stricter background rate: 0.04 vs model's 0.10 (was 0.05)
    bg_rate = result.get("background_rate", 0.0)
    if bg_rate > 0.04:
        excess = bg_rate - 0.04
        adj -= excess * 0.14  # coefficient raised from 0.12

    # Stricter activation volume: 1200 vs model's 1800 (was 1400)
    total_activations = result.get("total_activations", 0)
    if total_activations > 1200:
        adj -= (total_activations - 1200) / 3000 * 0.08

    # Deployment-cohort saturation penalty: >1500 cohort_waste events (was 1800)
    cohort_waste = result.get("cohort_waste", 0)
    if cohort_waste > 1500:
        adj -= (cohort_waste - 1500) / 6000 * 0.05  # coefficient raised from 0.04

    result["total_score"] = round(max(0.0, min(1.0, adj)), 4)
    return result
