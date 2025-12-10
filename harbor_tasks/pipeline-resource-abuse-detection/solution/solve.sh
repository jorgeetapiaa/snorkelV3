#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -euo pipefail

mkdir -p /app/src /app/output

cat >/app/src/detect_resource_abuse.py <<'PY'
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DATA_DIR = Path("/app/data")
OUTPUT_DIR = Path("/app/output")
RUNS_PATH = DATA_DIR / "pipeline_runs.json"
POLICY_PATH = DATA_DIR / "policy.json"
BASELINE_PATH = DATA_DIR / "baseline_usage.json"
REPORT_PATH = OUTPUT_DIR / "resource_abuse_report.json"
ALERT_PATH = OUTPUT_DIR / "alert.txt"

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

def parse_ts(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        cleaned = value.replace("Z", "+00:00")
        return datetime.fromisoformat(cleaned)
    except ValueError:
        return None


def coerce_int_if_whole(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value

def load_inputs() -> tuple[list[dict], dict, dict]:
    with open(RUNS_PATH, "r", encoding="utf-8") as f:
        runs = json.load(f)
    with open(POLICY_PATH, "r", encoding="utf-8") as f:
        policy = json.load(f)
    with open(BASELINE_PATH, "r", encoding="utf-8") as f:
        baseline = json.load(f)
    return runs, policy, baseline


def signal_checks(run: dict, policy: dict, baseline: dict) -> tuple[dict[str, bool], dict[str, float | None], bool]:
    commands = [str(cmd) for cmd in run.get("commands", [])]
    outbound_domains = [str(domain) for domain in run.get("outbound_domains", [])]
    image = str(run.get("image", ""))
    runner = str(run.get("runner", ""))
    duration_minutes = float(run.get("duration_minutes", 0) or 0)
    cpu_seconds = float(run.get("cpu_seconds", 0) or 0)
    egress_mb = float(run.get("egress_mb", 0) or 0)
    project = str(run.get("project", ""))
    job_id = str(run.get("job_id", ""))

    banned_commands = {item.casefold() for item in policy.get("banned_commands", [])}
    banned_domains = {item.casefold() for item in policy.get("banned_domains", [])}
    allowed_images = set(policy.get("allowed_images", []))
    trusted_registries = policy.get("trusted_registries", [])
    allowed_runners = set(policy.get("allowed_runners", []))

    baseline_entry = baseline.get(project, {}).get(job_id)
    baseline_used = baseline_entry is not None
    baseline_ratios: dict[str, float | None] = {"cpu_ratio": None, "egress_ratio": None, "duration_ratio": None}

    def contains_banned(values: list[str], banned: set[str]) -> bool:
        for value in values:
            lowered = value.casefold()
            if any(entry in lowered for entry in banned):
                return True
        return False

    def image_trusted(image_name: str) -> bool:
        return image_name in allowed_images or any(
            image_name.startswith(prefix) for prefix in trusted_registries
        )

    def cpu_ratio_exceeds() -> bool:
        if duration_minutes <= 0:
            return cpu_seconds > 0
        return (cpu_seconds / duration_minutes) > float(policy["max_cpu_seconds_per_minute"])

    def compute_ratio(observed: float, baseline_value: float) -> float | None:
        if baseline_value <= 0:
            return None
        return round(observed / baseline_value, 6)

    cpu_ratio = None
    egress_ratio = None
    duration_ratio = None
    if baseline_entry:
        cpu_ratio = compute_ratio(cpu_seconds / duration_minutes if duration_minutes > 0 else 0.0, float(baseline_entry["cpu_seconds_per_minute"]))
        egress_ratio = compute_ratio(egress_mb, float(baseline_entry["egress_mb"]))
        duration_ratio = compute_ratio(duration_minutes, float(baseline_entry["duration_minutes"]))
        baseline_ratios = {
            "cpu_ratio": cpu_ratio,
            "egress_ratio": egress_ratio,
            "duration_ratio": duration_ratio,
        }

    signals = {
        "untrusted_image": not image_trusted(image),
        "banned_command": contains_banned(commands, banned_commands),
        "banned_domain": contains_banned(outbound_domains, banned_domains),
        "cpu_spike": cpu_ratio_exceeds(),
        "egress_spike": egress_mb > float(policy["max_egress_mb"]),
        "long_running": duration_minutes > float(policy["max_duration_minutes"]),
        "unknown_runner": runner not in allowed_runners,
        "cpu_anomaly": baseline_used and cpu_ratio is not None and cpu_ratio > 1.5,
        "egress_anomaly": baseline_used and egress_ratio is not None and egress_ratio > 1.5,
        "duration_anomaly": baseline_used and duration_ratio is not None and duration_ratio > 1.5,
    }
    return signals, baseline_ratios, baseline_used


def risk_score(signals: dict[str, bool], policy: dict) -> int:
    weights = policy["weights"]
    return int(sum(weights[name] for name, active in signals.items() if active))


def risk_level(score: int) -> str:
    if score >= 6:
        return "critical"
    if score >= 3:
        return "high"
    return "moderate"


def build_report(runs: list[dict], policy: dict, baseline: dict) -> dict:
    summary_signals = {name: 0 for name in SIGNAL_ORDER}
    summary_suppressed = {name: 0 for name in SIGNAL_ORDER}
    flagged = []

    # precompute earliest timestamps per job for baseline windows
    run_timestamps: list[tuple[dict, datetime | None]] = []
    earliest_ts: dict[tuple[str, str], datetime] = {}
    for run in runs:
        ts = parse_ts(run.get("run_timestamp"))
        run_timestamps.append((run, ts))
        key = (str(run.get("project", "")), str(run.get("job_id", "")))
        if ts is not None:
            existing = earliest_ts.get(key)
            if existing is None or ts < existing:
                earliest_ts[key] = ts

    # sort runs chronologically for cooldown processing
    run_timestamps.sort(key=lambda pair: pair[1] or datetime.min.replace(tzinfo=timezone.utc))
    last_seen: dict[tuple[str, str, str], datetime] = {}

    for run, ts in run_timestamps:
        project = str(run.get("project", ""))
        job_id = str(run.get("job_id", ""))
        key = (project, job_id)
        baseline_entry = baseline.get(project, {}).get(job_id)
        baseline_used = False
        baseline_ratios: dict[str, float | None] = {"cpu_ratio": None, "egress_ratio": None, "duration_ratio": None}
        duration_minutes_val = run.get("duration_minutes", 0)
        cpu_seconds_val = run.get("cpu_seconds", 0)
        egress_mb_val = run.get("egress_mb", 0)
        duration_minutes = float(duration_minutes_val or 0)
        cpu_seconds = float(cpu_seconds_val or 0)
        egress_mb = float(egress_mb_val or 0)

        if baseline_entry and ts is not None and key in earliest_ts:
            window_days = float(baseline_entry.get("window_days", 0) or 0)
            if window_days > 0:
                window_seconds = window_days * 86400
                if (ts - earliest_ts[key]).total_seconds() <= window_seconds:
                    baseline_used = True
            else:
                baseline_used = True

        # compute ratios regardless of duration>0 when baseline is used
        if baseline_used:
            def compute_ratio(observed: float, baseline_value: float) -> float | None:
                if baseline_value <= 0:
                    return None
                return round(observed / baseline_value, 6)

            cpu_ratio = compute_ratio(cpu_seconds / duration_minutes if duration_minutes > 0 else 0.0, float(baseline_entry["cpu_seconds_per_minute"]))
            egress_ratio = compute_ratio(egress_mb, float(baseline_entry["egress_mb"]))
            duration_ratio = compute_ratio(duration_minutes, float(baseline_entry["duration_minutes"]))
            baseline_ratios = {"cpu_ratio": cpu_ratio, "egress_ratio": egress_ratio, "duration_ratio": duration_ratio}

        signals = {
            "untrusted_image": str(run.get("image", "")) not in set(policy.get("allowed_images", []))
            and not any(str(run.get("image", "")).startswith(prefix) for prefix in policy.get("trusted_registries", [])),
            "banned_command": False,
            "banned_domain": False,
            "cpu_spike": (cpu_seconds > 0) if duration_minutes <= 0 else (cpu_seconds / duration_minutes) > float(policy["max_cpu_seconds_per_minute"]),
            "egress_spike": egress_mb > float(policy["max_egress_mb"]),
            "long_running": duration_minutes > float(policy["max_duration_minutes"]),
            "unknown_runner": str(run.get("runner", "")) not in set(policy.get("allowed_runners", [])),
            "cpu_anomaly": baseline_used and baseline_ratios["cpu_ratio"] is not None and baseline_ratios["cpu_ratio"] > 1.5,
            "egress_anomaly": baseline_used and baseline_ratios["egress_ratio"] is not None and baseline_ratios["egress_ratio"] > 1.5,
            "duration_anomaly": baseline_used and baseline_ratios["duration_ratio"] is not None and baseline_ratios["duration_ratio"] > 1.5,
        }

        # banned checks
        banned_commands = {item.casefold() for item in policy.get("banned_commands", [])}
        banned_domains = {item.casefold() for item in policy.get("banned_domains", [])}
        for cmd in run.get("commands", []):
            lowered = str(cmd).casefold()
            if any(entry in lowered for entry in banned_commands):
                signals["banned_command"] = True
                break
        for domain in run.get("outbound_domains", []):
            lowered = str(domain).casefold()
            if any(entry in lowered for entry in banned_domains):
                signals["banned_domain"] = True
                break

        # apply cooldown suppression
        cooldown_suppressed: list[str] = []
        if ts is not None:
            for name, active in list(signals.items()):
                if not active:
                    continue
                cooldown_minutes = float(policy.get("cooldowns_minutes", {}).get(name, 0) or 0)
                if cooldown_minutes <= 0:
                    continue
                last_ts = last_seen.get((run.get("pipeline_id", ""), job_id, name))
                if last_ts is not None and (ts - last_ts).total_seconds() < cooldown_minutes * 60:
                    signals[name] = False
                    cooldown_suppressed.append(name)
                    summary_suppressed[name] += 1
        # update last_seen after evaluating current run
        if ts is not None:
            for name, active in signals.items():
                if active:
                    last_seen[(run.get("pipeline_id", ""), job_id, name)] = ts

        # weight overrides
        applied_weights: dict[str, int] = {}
        overrides = policy.get("weights_overrides", {})
        for name in SIGNAL_ORDER:
            weight = policy["weights"][name]
            project_override = overrides.get("project", {}).get(project, {}).get(name)
            if project_override is not None:
                weight = project_override
            runner_override = overrides.get("runner", {}).get(str(run.get("runner", "")), {}).get(name)
            if runner_override is not None:
                weight = runner_override
            applied_weights[name] = weight

        # summary signals after suppression
        for name, active in signals.items():
            if active:
                summary_signals[name] += 1

        triggered_signals = [name for name in SIGNAL_ORDER if signals[name]]
        active_weights = {name: applied_weights[name] for name in triggered_signals}
        score = int(sum(active_weights.values()))
        level = risk_level(score)
        top_signals = sorted(triggered_signals, key=lambda n: (-active_weights[n], SIGNAL_ORDER.index(n)))

        if score >= int(policy["anomaly_score_threshold"]):
            flagged.append(
                {
                    "pipeline_id": run.get("pipeline_id"),
                    "job_id": job_id,
                    "project": project,
                    "runner": run.get("runner"),
                    "image": run.get("image"),
                    "duration_minutes": coerce_int_if_whole(duration_minutes_val),
                    "cpu_seconds": coerce_int_if_whole(cpu_seconds_val),
                    "egress_mb": coerce_int_if_whole(egress_mb_val),
                    "triggered_signals": triggered_signals,
                    "risk_score": score,
                    "risk_level": level,
                    "baseline_used": baseline_used,
                    "baseline_ratios": baseline_ratios,
                    "top_signals": top_signals,
                    "cooldown_suppressed_signals": cooldown_suppressed,
                    "applied_weights": applied_weights,
                }
            )

    flagged.sort(key=lambda item: (-item["risk_score"], str(item["job_id"])))
    report = {
        "summary": {
            "total_runs": len(runs),
            "flagged_runs": len(flagged),
            "signals": summary_signals,
            "suppressed_signals": summary_suppressed,
        },
        "flagged": flagged,
    }
    return report


def main() -> None:
    runs, policy, baseline = load_inputs()
    report = build_report(runs, policy, baseline)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, sort_keys=False)
    alert_text = "ALERT: resource abuse detected" if report["flagged"] else "CLEAN: no resource abuse found"
    with open(ALERT_PATH, "w", encoding="utf-8") as f:
        f.write(alert_text + "\n")


if __name__ == "__main__":
    main()
PY

python3 /app/src/detect_resource_abuse.py
