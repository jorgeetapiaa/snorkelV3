"""Milestone 1: verify all binary classification metrics computed correctly (composite_score >= 0.98)."""
import json
import subprocess

_CONFIG = "/app/task_file/input_data/config.json"
_PREDS  = "/app/task_file/input_data/predictions.jsonl"
_RESULT = "/app/task_file/output_data/metrics.json"

# Pre-computed expected values for the default dataset (threshold=0.5, positive_label=1)
_EXPECTED = {
    "accuracy":          0.7500,
    "precision":         0.7273,
    "recall":            0.8000,
    "f1":                0.7619,
    "specificity":       0.7000,
    "balanced_accuracy": 0.7500,
    "mcc":               0.5024,
    "log_loss":          0.4778,
    "cohen_kappa":       0.5000,
    "false_alarm_rate":  0.3000,
}


def test_metrics_correctness():
    """All ten metrics must be within tolerance 0.005 (composite_score >= 0.98)."""
    result = json.load(open(_RESULT))
    TOL = 0.005
    fields = list(_EXPECTED.keys())
    ok = sum(
        1 for f in fields
        if result.get(f) is not None and abs(result[f] - _EXPECTED[f]) <= TOL
    )
    score = ok / len(fields)
    assert score >= 0.98, (
        f"composite_score {score:.4f} < 0.98 ({ok}/{len(fields)} checks passed)\n"
        + "\n".join(
            f"  {f}: got {result.get(f)}, want {_EXPECTED[f]}"
            for f in fields
        )
    )


def test_dynamic_threshold():
    """Binary must recompute correctly for threshold=0.6, preventing hardcoded outputs."""
    expected_06 = {
        "accuracy":          0.7300,
        "precision":         0.7170,
        "recall":            0.7600,
        "f1":                0.7379,
        "specificity":       0.7000,
        "balanced_accuracy": 0.7300,
        "mcc":               0.4608,
        "log_loss":          0.4778,
        "cohen_kappa":       0.4600,
        "false_alarm_rate":  0.3000,
    }
    orig = json.load(open(_CONFIG))
    alt = {"threshold": 0.6, "positive_label": orig["positive_label"]}
    try:
        with open(_CONFIG, "w") as f:
            json.dump(alt, f)
        proc = subprocess.run(["/tmp/mlmetrics"], capture_output=True, timeout=30)
        assert proc.returncode == 0, f"Binary failed with threshold=0.6: {proc.stderr.decode()}"
        result = json.load(open(_RESULT))
        for field, want in expected_06.items():
            got = result.get(field)
            assert got is not None and abs(got - want) <= 0.01, (
                f"threshold=0.6, {field}: got {got}, want {want}"
            )
    finally:
        with open(_CONFIG, "w") as f:
            json.dump(orig, f)
        subprocess.run(["/tmp/mlmetrics"], capture_output=True, timeout=30)


def test_dynamic_threshold_low():
    """Binary must recompute correctly for threshold=0.3, preventing hardcoded outputs."""
    expected_03 = {
        "accuracy":          0.8500,
        "precision":         0.7692,
        "recall":            1.0000,
        "f1":                0.8696,
        "specificity":       0.7000,
        "balanced_accuracy": 0.8500,
        "mcc":               0.7338,
        "log_loss":          0.4778,
        "cohen_kappa":       0.7000,
        "false_alarm_rate":  0.3000,
    }
    orig = json.load(open(_CONFIG))
    alt = {"threshold": 0.3, "positive_label": orig["positive_label"]}
    try:
        with open(_CONFIG, "w") as f:
            json.dump(alt, f)
        proc = subprocess.run(["/tmp/mlmetrics"], capture_output=True, timeout=30)
        assert proc.returncode == 0, f"Binary failed with threshold=0.3: {proc.stderr.decode()}"
        result = json.load(open(_RESULT))
        for field, want in expected_03.items():
            got = result.get(field)
            assert got is not None and abs(got - want) <= 0.01, (
                f"threshold=0.3, {field}: got {got}, want {want}"
            )
    finally:
        with open(_CONFIG, "w") as f:
            json.dump(orig, f)
        subprocess.run(["/tmp/mlmetrics"], capture_output=True, timeout=30)


def test_output_field_types():
    """Output must have exactly ten numeric fields matching the required names."""
    result = json.load(open(_RESULT))
    assert isinstance(result, dict), "metrics.json must be a JSON object"
    required = set(_EXPECTED.keys())
    actual_keys = set(result.keys())
    assert actual_keys == required, (
        f"Expected exactly these fields: {sorted(required)}, got: {sorted(actual_keys)}"
    )
    for field in required:
        assert isinstance(result[field], (int, float)), (
            f"{field} must be a number, got {type(result[field]).__name__}"
        )
