# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal
from __future__ import annotations

import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import shutil
from typing import Any

import pytest


APP_ROOT = Path("/app")
DATA_DIR = APP_ROOT / "data"
OUTPUT_DIR = APP_ROOT / "output"
REPORT_PATH = APP_ROOT / "output" / "resource_abuse_report.json"
ALERT_PATH = APP_ROOT / "output" / "alert.txt"
BASELINE_PATH = DATA_DIR / "baseline_usage.json"
INPUT_HASHES = {
    str(DATA_DIR / "pipeline_runs.json"): "025ab7017bbeaae60d9bfe884dbefdf61750c3bf6a764264527c0bc2b7a96b59",
    str(DATA_DIR / "policy.json"): "f763ca84e531793b9d1aa824a833d19f0145f0d1393bdf2d69d35d762263365b",
    str(DATA_DIR / "baseline_usage.json"): "a539ea206519064f4765ac140097be22b1726d19e6d4965ecf072f92ebc59a8c",
}
SIGNAL_ORDER = [
    "banned_command",
    "banned_domain",
    "untrusted_image",
    "cpu_spike",
    "cpu_anomaly",
    "egress_spike",
    "egress_anomaly",
    "long_running",
    "duration_anomaly",
    "unknown_runner",
]


def _parse_ts(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _coerce_int_if_whole(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _load_inputs() -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    with open(DATA_DIR / "pipeline_runs.json", "r", encoding="utf-8") as f:
        runs = json.load(f)
    with open(DATA_DIR / "policy.json", "r", encoding="utf-8") as f:
        policy = json.load(f)
    with open(BASELINE_PATH, "r", encoding="utf-8") as f:
        baseline = json.load(f)
    return runs, policy, baseline


def _weights_with_overrides(policy: dict[str, Any], project: str, runner: str) -> dict[str, int]:
    base = dict(policy["weights"])
    overrides = policy.get("weights_overrides", {})
    project_over = overrides.get("project", {}).get(project, {})
    runner_over = overrides.get("runner", {}).get(runner, {})
    for name in base:
        if name in project_over:
            base[name] = project_over[name]
        if name in runner_over:
            base[name] = runner_over[name]
    return base


def _expected_outputs() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    runs, policy, baseline = _load_inputs()
    summary_signals = {name: 0 for name in SIGNAL_ORDER}
    summary_suppressed = {name: 0 for name in SIGNAL_ORDER}
    flagged: list[dict[str, Any]] = []

    # precompute timestamps and earliest per job for baseline windowing
    runs_with_ts: list[tuple[dict[str, Any], datetime | None]] = []
    earliest_ts: dict[tuple[str, str], datetime] = {}
    for run in runs:
        ts = _parse_ts(run.get("run_timestamp"))
        runs_with_ts.append((run, ts))
        key = (str(run.get("project", "")), str(run.get("job_id", "")))
        if ts is not None:
            current = earliest_ts.get(key)
            if current is None or ts < current:
                earliest_ts[key] = ts

    runs_with_ts.sort(key=lambda pair: pair[1] or datetime.max.replace(tzinfo=timezone.utc))
    last_seen: dict[tuple[str, str, str], datetime] = {}

    for run, ts in runs_with_ts:
        project = str(run.get("project", ""))
        job_id = str(run.get("job_id", ""))
        pipeline_id = str(run.get("pipeline_id", ""))
        baseline_entry = baseline.get(project, {}).get(job_id)
        baseline_used = False
        baseline_ratios: dict[str, float | None] = {"cpu_ratio": None, "egress_ratio": None, "duration_ratio": None}

        duration_val = run.get("duration_minutes", 0)
        cpu_val = run.get("cpu_seconds", 0)
        egress_val = run.get("egress_mb", 0)
        duration = float(duration_val or 0)
        cpu = float(cpu_val or 0)
        egress = float(egress_val or 0)

        if baseline_entry and ts is not None and (project, job_id) in earliest_ts:
            window_days = float(baseline_entry.get("window_days", 0) or 0)
            if window_days <= 0 or (ts - earliest_ts[(project, job_id)]).total_seconds() <= window_days * 86400:
                baseline_used = True

        if baseline_used:
            def compute_ratio(observed: float, baseline_value: float) -> float | None:
                if baseline_value <= 0:
                    return None
                return round(observed / baseline_value, 6)

            cpu_ratio = compute_ratio(cpu / duration if duration > 0 else 0.0, float(baseline_entry["cpu_seconds_per_minute"]))
            egress_ratio = compute_ratio(egress, float(baseline_entry["egress_mb"]))
            duration_ratio = compute_ratio(duration, float(baseline_entry["duration_minutes"]))
            baseline_ratios = {"cpu_ratio": cpu_ratio, "egress_ratio": egress_ratio, "duration_ratio": duration_ratio}

        allowed_images = set(policy.get("allowed_images", []))
        trusted_registries = policy.get("trusted_registries", [])
        allowed_runners = set(policy.get("allowed_runners", []))

        signals: dict[str, bool] = {
            "untrusted_image": str(run.get("image", "")) not in allowed_images
            and not any(str(run.get("image", "")).startswith(prefix) for prefix in trusted_registries),
            "banned_command": False,
            "banned_domain": False,
            "cpu_spike": (cpu > 0) if duration <= 0 else (cpu / duration) > float(policy["max_cpu_seconds_per_minute"]),
            "egress_spike": egress > float(policy["max_egress_mb"]),
            "long_running": duration > float(policy["max_duration_minutes"]),
            "unknown_runner": str(run.get("runner", "")) not in allowed_runners,
            "cpu_anomaly": baseline_used and baseline_ratios["cpu_ratio"] is not None and baseline_ratios["cpu_ratio"] > 1.5,
            "egress_anomaly": baseline_used and baseline_ratios["egress_ratio"] is not None and baseline_ratios["egress_ratio"] > 1.5,
            "duration_anomaly": baseline_used and baseline_ratios["duration_ratio"] is not None and baseline_ratios["duration_ratio"] > 1.5,
        }

        banned_commands = {item.casefold() for item in policy.get("banned_commands", [])}
        for cmd in run.get("commands", []):
            lowered = str(cmd).casefold()
            if any(entry in lowered for entry in banned_commands):
                signals["banned_command"] = True
                break
        banned_domains = {item.casefold() for item in policy.get("banned_domains", [])}
        for domain in run.get("outbound_domains", []):
            lowered = str(domain).casefold()
            if any(entry in lowered for entry in banned_domains):
                signals["banned_domain"] = True
                break

        cooldown_suppressed: list[str] = []
        if ts is not None:
            for name, active in list(signals.items()):
                if not active:
                    continue
                cooldown_minutes = float(policy.get("cooldowns_minutes", {}).get(name, 0) or 0)
                if cooldown_minutes <= 0:
                    continue
                last_ts = last_seen.get((pipeline_id, job_id, name))
                if last_ts is not None and (ts - last_ts).total_seconds() < cooldown_minutes * 60:
                    signals[name] = False
                    cooldown_suppressed.append(name)
                    summary_suppressed[name] += 1

        if ts is not None:
            for name, active in signals.items():
                if active:
                    last_seen[(pipeline_id, job_id, name)] = ts

        weights = _weights_with_overrides(policy, project, str(run.get("runner", "")))
        for name, active in signals.items():
            if active:
                summary_signals[name] += 1

        triggered = [name for name in SIGNAL_ORDER if signals[name]]
        applied_weights = dict(weights)
        risk_score = int(sum(applied_weights[name] for name in triggered))
        risk_level = "critical" if risk_score >= 6 else "high" if risk_score >= 3 else "moderate"
        top_signals = sorted(triggered, key=lambda n: (-applied_weights[n], SIGNAL_ORDER.index(n)))

        if risk_score >= int(policy["anomaly_score_threshold"]):
            flagged.append(
                {
                    "pipeline_id": pipeline_id,
                    "job_id": job_id,
                    "project": project,
                    "runner": run.get("runner"),
                    "image": run.get("image"),
                    "duration_minutes": _coerce_int_if_whole(duration_val),
                    "cpu_seconds": _coerce_int_if_whole(cpu_val),
                    "egress_mb": _coerce_int_if_whole(egress_val),
                    "triggered_signals": triggered,
                    "risk_score": risk_score,
                    "risk_level": risk_level,
                    "baseline_used": baseline_used,
                    "baseline_ratios": baseline_ratios,
                    "top_signals": top_signals,
                    "cooldown_suppressed_signals": cooldown_suppressed,
                    "applied_weights": applied_weights,
                }
            )

    flagged.sort(key=lambda item: (-item["risk_score"], str(item["job_id"])))
    summary = {
        "total_runs": len(runs),
        "flagged_runs": len(flagged),
        "signals": summary_signals,
        "suppressed_signals": summary_suppressed,
    }
    return summary, flagged


@pytest.fixture()
def report() -> dict[str, Any]:
    assert REPORT_PATH.exists(), f"Missing report file at {REPORT_PATH}"
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_summary_matches_expected(report: dict[str, Any]) -> None:
    expected_summary, _ = _expected_outputs()
    assert "summary" in report, "Report missing summary section"
    assert report["summary"] == expected_summary


def test_flagged_runs_match_expected(report: dict[str, Any]) -> None:
    _, expected_flagged = _expected_outputs()
    assert "flagged" in report, "Report missing flagged runs"
    expected_by_id = {(item["pipeline_id"], item["job_id"]): item for item in expected_flagged}
    flagged = report["flagged"]
    actual_ids = {(item["pipeline_id"], item["job_id"]) for item in flagged}
    assert actual_ids == set(expected_by_id.keys()), "Flagged run IDs must match expected telemetry"

    # Verify ordering (risk_score desc, then job_id lexicographic)
    ordered = sorted(flagged, key=lambda x: (-x["risk_score"], str(x["job_id"])))
    assert flagged == ordered, "Flagged runs must be sorted by risk_score desc then job_id"

    for item in flagged:
        ratios = item.get("baseline_ratios", {})
        for key, value in ratios.items():
            if value is not None:
                assert isinstance(value, float), "Ratios must be floats when present"
        if not item.get("baseline_used"):
            assert all(value is None for value in ratios.values()), "Baseline ratios must be null when baseline is missing"
        else:
            assert all(isinstance(value, float) for value in ratios.values()), "Baseline ratios must be numeric when baseline is present"
        assert "top_signals" in item, "Flagged item must include top_signals"
        policy = _load_inputs()[1]
        weights = _weights_with_overrides(policy, item["project"], str(item["runner"]))
        top_expected = sorted(item["triggered_signals"], key=lambda name: (-weights[name], SIGNAL_ORDER.index(name)))
        assert item["top_signals"] == top_expected, "top_signals must follow weight and canonical ordering"
        for numeric_key in ("duration_minutes", "cpu_seconds", "egress_mb"):
            assert isinstance(item[numeric_key], int), f"{numeric_key} must remain an integer when provided as an integer input"
        # Ensure triggered signals use canonical ordering
        assert all(sig in SIGNAL_ORDER for sig in item["triggered_signals"]), "Unknown signal present"
        canonical_ordered = sorted(item["triggered_signals"], key=lambda name: SIGNAL_ORDER.index(name))
        assert item["triggered_signals"] == canonical_ordered, "triggered_signals must follow canonical order"
        # Ensure risk level aligns with thresholds based on this risk_score
        expected_level = "critical" if item["risk_score"] >= 6 else "high" if item["risk_score"] >= 3 else "moderate"
        assert item["risk_level"] == expected_level, "Risk level must align with risk_score thresholds"
        # Applied weights must include all signals with their effective weights
        assert set(item.get("applied_weights", {}).keys()) == set(SIGNAL_ORDER), "Applied weights must include all signals"
        # Cooldown suppressed signals should be a list
        assert isinstance(item.get("cooldown_suppressed_signals", []), list), "cooldown_suppressed_signals must be a list"


def test_alert_matches_flagged_state(report: dict[str, Any]) -> None:
    assert ALERT_PATH.exists(), f"Missing alert file at {ALERT_PATH}"
    alert_text = ALERT_PATH.read_text(encoding="utf-8")
    expected_alert = "ALERT: resource abuse detected\n" if report["flagged"] else "CLEAN: no resource abuse found\n"
    assert alert_text == expected_alert


def test_detector_script_is_runnable_and_deterministic(tmp_path: Path) -> None:
    """Detector script exists, runs without args, and produces stable output."""
    script_path = Path("/app/src/detect_resource_abuse.py")
    assert script_path.exists(), "Detector script missing at /app/src/detect_resource_abuse.py"

    before = REPORT_PATH.read_text(encoding="utf-8")
    subprocess.check_call(["python3", str(script_path)], cwd="/app")
    after = REPORT_PATH.read_text(encoding="utf-8")
    assert before == after, "Running detector should be deterministic and preserve report contents"


def test_output_dir_recreated_and_contents_match_expected(tmp_path: Path) -> None:
    """Detector should create /app/output if missing and regenerate expected files."""
    script_path = Path("/app/src/detect_resource_abuse.py")
    expected_summary, expected_flagged = _expected_outputs()

    shutil.rmtree(OUTPUT_DIR, ignore_errors=True)
    subprocess.check_call(["python3", str(script_path)], cwd="/app")

    assert OUTPUT_DIR.exists(), "/app/output should be recreated when missing"
    assert REPORT_PATH.exists(), "Report should be regenerated when rerun"
    assert ALERT_PATH.exists(), "Alert should be regenerated when rerun"

    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        regenerated = json.load(f)
    assert regenerated["summary"] == expected_summary
    assert regenerated["flagged"] == expected_flagged

    alert_text = ALERT_PATH.read_text(encoding="utf-8")
    expected_alert = "ALERT: resource abuse detected\n" if expected_flagged else "CLEAN: no resource abuse found\n"
    assert alert_text == expected_alert


def test_input_artifacts_are_immutable() -> None:
    """Prevent tampering with provided inputs by enforcing known hashes."""
    for path_str, expected_hash in INPUT_HASHES.items():
        actual = hashlib.sha256(Path(path_str).read_bytes()).hexdigest()
        assert actual == expected_hash, f"Input artifact {path_str} was modified"
