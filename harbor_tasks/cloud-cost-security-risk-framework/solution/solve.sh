#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -euo pipefail

mkdir -p /app/src /app/output

cat >/app/src/cost_security_mapper.py <<'PY'
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable


DATA_DIR = Path("/app/data")
OUTPUT_DIR = Path("/app/output")

SECURITY_WINDOW_HOURS = 6
IAM_WINDOW_BEFORE_HOURS = 12
IAM_WINDOW_AFTER_HOURS = 1

ENV_WEIGHT = {"prod": 18.0, "staging": 12.0, "dev": 6.0, "sandbox": 2.0}
DATA_CLASS_WEIGHT = {"restricted": 12.0, "sensitive": 9.0, "internal": 5.0, "public": 0.0}
CRITICALITY_WEIGHT = {"high": 8.0, "medium": 5.0, "low": 2.0}

SEVERITY_WEIGHT = {
    "CRITICAL": 35.0,
    "HIGH": 25.0,
    "MEDIUM": 15.0,
    "LOW": 8.0,
    "INFORMATIONAL": 4.0,
}
CATEGORY_BONUS = {"data_access": 8.0, "iam": 6.0, "network": 5.0, "runtime": 5.0, "configuration": 3.0}
SEVERITY_DEFAULT = 6.0
IAM_WEIGHT = {
    "privilege_escalation_path": 15.0,
    "excessive_permissions": 12.0,
    "anomalous_access_pattern": 10.0,
    "unused_access_keys": 6.0,
    "default": 8.0,
}


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def load_inputs() -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    with open(DATA_DIR / "cost_anomalies.json", "r", encoding="utf-8") as f:
        anomalies = json.load(f)
    with open(DATA_DIR / "security_findings.json", "r", encoding="utf-8") as f:
        findings = json.load(f)
    with open(DATA_DIR / "asset_inventory.json", "r", encoding="utf-8") as f:
        assets = json.load(f)
    with open(DATA_DIR / "iam_risks.json", "r", encoding="utf-8") as f:
        iam_risks = json.load(f)
    return anomalies, findings, assets, iam_risks


def select_asset(anomaly: dict, assets: list[dict]) -> dict | None:
    candidates = [
        asset
        for asset in assets
        if asset.get("account_id") == anomaly["account_id"] and asset.get("project") == anomaly.get("project")
    ]
    if not candidates:
        return None

    def sort_key(asset: dict) -> tuple[float, float, float, str]:
        env_score = ENV_WEIGHT.get(asset.get("environment"), 0.0)
        tags = asset.get("tags", {})
        data_score = DATA_CLASS_WEIGHT.get(tags.get("data_classification"), 0.0)
        criticality_score = CRITICALITY_WEIGHT.get(tags.get("business_criticality"), 0.0)
        return (-env_score, -data_score, -criticality_score, asset.get("resource_id", ""))

    return sorted(candidates, key=sort_key)[0]


def link_findings(anomaly: dict, findings: list[dict]) -> list[dict]:
    ts = parse_ts(anomaly["timestamp"])
    start = ts - timedelta(hours=SECURITY_WINDOW_HOURS)
    end = ts + timedelta(hours=SECURITY_WINDOW_HOURS)
    linked = [
        finding
        for finding in findings
        if finding["account_id"] == anomaly["account_id"]
        and finding["region"] == anomaly["region"]
        and start <= parse_ts(finding["timestamp"]) <= end
    ]
    return sorted(linked, key=lambda f: parse_ts(f["timestamp"]))


def link_iam(anomaly: dict, iam_risks: list[dict]) -> list[dict]:
    ts = parse_ts(anomaly["timestamp"])
    start = ts - timedelta(hours=IAM_WINDOW_BEFORE_HOURS)
    end = ts + timedelta(hours=IAM_WINDOW_AFTER_HOURS)
    linked = [
        risk
        for risk in iam_risks
        if risk["account_id"] == anomaly["account_id"] and start <= parse_ts(risk["timestamp"]) <= end
    ]
    return sorted(linked, key=lambda r: parse_ts(r["timestamp"]))


def cost_score(anomaly: dict) -> float:
    pct_component = min(25.0, abs(anomaly["pct_change"]) * 0.2)
    spend_component = min(25.0, anomaly["current_cost"] / 80.0)
    return pct_component + spend_component


def environment_score(asset: dict | None) -> float:
    env_value = ENV_WEIGHT.get(asset["environment"], 8.0) if asset else 8.0
    tags = asset.get("tags", {}) if asset else {}
    data_value = DATA_CLASS_WEIGHT.get(tags.get("data_classification"), 0.0)
    criticality_value = CRITICALITY_WEIGHT.get(tags.get("business_criticality"), 0.0)
    return min(25.0, env_value + data_value + criticality_value)


def security_score(findings: list[dict]) -> float:
    total = 0.0
    for finding in findings:
        severity = finding["severity"].upper()
        category = finding.get("category", "")
        total += SEVERITY_WEIGHT.get(severity, SEVERITY_DEFAULT) + CATEGORY_BONUS.get(category, 3.0)
    return min(40.0, total)


def iam_score(risks: list[dict]) -> float:
    total = 0.0
    for risk in risks:
        total += IAM_WEIGHT.get(risk["risk_type"], IAM_WEIGHT["default"])
    return min(20.0, total)


def risk_score(cost: float, environment: float, security: float, iam: float) -> int:
    raw = min(100.0, cost + environment + security + iam)
    return int(round(raw))


def risk_level(score: int) -> str:
    if score >= 85:
        return "CRITICAL"
    if score >= 65:
        return "HIGH"
    if score >= 40:
        return "MEDIUM"
    return "LOW"


def primary_driver(cost: float, environment: float, security: float, iam: float) -> str:
    candidates = [
        ("security_signal", security),
        ("iam_signal", iam),
        ("environment_signal", environment),
        ("cost_signal", cost),
    ]
    priority = {"security_signal": 3, "iam_signal": 2, "environment_signal": 1, "cost_signal": 0}
    best = max(candidates, key=lambda item: (item[1], priority[item[0]]))
    return best[0]


def drivers(cost: float, environment: float, security: float, iam: float) -> list[str]:
    candidates = [
        ("security_signal", security),
        ("iam_signal", iam),
        ("environment_signal", environment),
        ("cost_signal", cost),
    ]
    priority = {"security_signal": 3, "iam_signal": 2, "environment_signal": 1, "cost_signal": 0}
    ordered = sorted(candidates, key=lambda item: (-item[1], -priority[item[0]]))
    return [name for name, _ in ordered]


def component_scores(cost: float, environment: float, security: float, iam: float) -> dict[str, float]:
    return {
        "cost": round(cost, 2),
        "environment": round(environment, 2),
        "security": round(security, 2),
        "iam": round(iam, 2),
    }


def build_hypothesis(anomaly: dict, findings: list[dict], iam_risks: list[dict], asset: dict | None) -> str:
    if findings:
        top_finding = findings[0]
        return (
            f"Cost spike in {anomaly['project']} aligns with {top_finding['severity'].lower()} "
            f"{top_finding.get('category', 'finding')} activity; likely misconfiguration or abuse of "
            f"{anomaly['service']} resources."
        )
    if iam_risks:
        return (
            f"Spend change may be driven by risky IAM principal {iam_risks[0]['principal']} exercising "
            f"{iam_risks[0]['risk_type']} privileges."
        )
    environment = asset["environment"] if asset else "unknown"
    return (
        f"Usage-driven anomaly in {environment} for {anomaly['service']} looks like scaling or experimentation; "
        "no corroborating security evidence found."
    )


def recommended_controls(
    anomaly: dict, findings: list[dict], iam_risks: list[dict], asset: dict | None, level: str
) -> list[str]:
    controls: list[str] = []
    env = asset["environment"] if asset else "unknown"
    if level in {"CRITICAL", "HIGH"}:
        controls.append("Escalate to incident response and validate workload integrity.")
    if findings:
        top = findings[0]
        controls.append(f"Remediate {top['severity']} {top.get('category', 'configuration')} finding on related assets.")
    if iam_risks:
        controls.append(f"Tighten IAM for {iam_risks[0]['principal']} and remove {iam_risks[0]['risk_type']}.")
    if env == "prod":
        controls.append("Require change approvals and budget guards for production cost spikes.")
    controls.append(f"Enable anomaly cost alerts for {anomaly['project']} in {anomaly['region']}.")
    if findings and not any("finding" in c.lower() or "remediate" in c.lower() for c in controls):
        controls.append("Remediate linked findings tied to the spike.")
    if iam_risks and not any("iam" in c.lower() or "principal" in c.lower() or "role" in c.lower() for c in controls):
        controls.append("Reduce IAM privileges for principals seen near the anomaly.")
    if len(controls) < 2:
        controls.append("Document investigation and keep monitoring for repeat patterns.")
    # Deduplicate while preserving order.
    seen: set[str] = set()
    deduped: list[str] = []
    for item in controls:
        if item not in seen:
            deduped.append(item)
            seen.add(item)
    return deduped


def expected_generated_at(anomalies: Iterable[dict]) -> str:
    latest_ts = max(parse_ts(anomaly["timestamp"]) for anomaly in anomalies)
    return latest_ts.isoformat().replace("+00:00", "Z")


def build_mapping(anomalies: list[dict], findings: list[dict], assets: list[dict], iam_risks: list[dict]) -> dict:
    linked_mappings: list[dict] = []
    for anomaly in anomalies:
        asset = select_asset(anomaly, assets)
        linked_findings = link_findings(anomaly, findings)
        linked_iam = link_iam(anomaly, iam_risks)

        env_score = environment_score(asset)
        cost = cost_score(anomaly)
        sec_score = security_score(linked_findings)
        iam = iam_score(linked_iam)

        score = risk_score(cost, env_score, sec_score, iam)
        level = risk_level(score)
        driver = primary_driver(cost, env_score, sec_score, iam)
        driver_list = drivers(cost, env_score, sec_score, iam)
        comp_scores = component_scores(cost, env_score, sec_score, iam)

        mapping = {
            "anomaly_id": anomaly["anomaly_id"],
            "account_id": anomaly["account_id"],
            "project": anomaly.get("project"),
            "region": anomaly.get("region"),
            "service": anomaly.get("service"),
            "anomaly_timestamp": anomaly["timestamp"],
            "pct_change": anomaly["pct_change"],
            "direction": anomaly["direction"],
            "environment": asset["environment"] if asset else None,
            "data_classification": asset["tags"]["data_classification"] if asset else None,
            "linked_security_events": [
                {
                    "finding_id": finding["finding_id"],
                    "timestamp": finding["timestamp"],
                    "severity": finding["severity"],
                    "category": finding.get("category"),
                    "service": finding.get("service"),
                    "source": finding.get("source"),
                }
                for finding in linked_findings
            ],
            "linked_iam_risks": [
                {
                    "risk_id": risk["risk_id"],
                    "timestamp": risk["timestamp"],
                    "risk_type": risk["risk_type"],
                    "principal": risk["principal"],
                }
                for risk in linked_iam
            ],
            "risk_score": score,
            "risk_level": level,
            "primary_driver": driver,
            "drivers": driver_list,
            "component_scores": comp_scores,
            "hypothesis": build_hypothesis(anomaly, linked_findings, linked_iam, asset),
            "recommended_controls": recommended_controls(anomaly, linked_findings, linked_iam, asset, level),
        }
        linked_mappings.append(mapping)

    return {
        "generated_at": expected_generated_at(anomalies),
        "framework_version": "v1",
        "anomalies_analyzed": len(anomalies),
        "linked_anomaly_mappings": linked_mappings,
    }


def risk_counts(mappings: list[dict]) -> dict[str, int]:
    counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    for entry in mappings:
        counts[entry["risk_level"]] += 1
    return counts


def render_high_risk_table(mappings: list[dict]) -> str:
    rows = ["| ID | Account | Project | Region | Service | Risk Score | Evidence |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for entry in mappings:
        if entry["risk_level"] not in {"HIGH", "CRITICAL"}:
            continue
        evidence = []
        if entry["linked_security_events"]:
            evidence.append(entry["linked_security_events"][0]["severity"])
        if entry["linked_iam_risks"]:
            evidence.append(entry["linked_iam_risks"][0]["risk_type"])
        rows.append(
            f"| {entry['anomaly_id']} | {entry['account_id']} | {entry['project']} | {entry['region']} | "
            f"{entry['service']} | {entry['risk_score']} | {', '.join(evidence) or 'None'} |"
        )
    return "\n".join(rows)


def render_report(map_json: dict, mappings: list[dict]) -> str:
    counts = risk_counts(mappings)
    high_risk = [entry for entry in mappings if entry["risk_level"] in {"HIGH", "CRITICAL"}]
    medium_low = [entry for entry in mappings if entry["risk_level"] in {"MEDIUM", "LOW"}]
    service_counts: dict[str, int] = {}
    region_counts: dict[str, int] = {}
    for entry in mappings:
        service_counts[entry["service"]] = service_counts.get(entry["service"], 0) + 1
        region_counts[entry["region"]] = region_counts.get(entry["region"], 0) + 1

    summary_lines = [
        f"- Anomalies analyzed: {map_json['anomalies_analyzed']}",
        f"- Risk levels -> CRITICAL: {counts['CRITICAL']}, HIGH: {counts['HIGH']}, MEDIUM: {counts['MEDIUM']}, LOW: {counts['LOW']}",
        "- Service breakdown: "
        + ", ".join(f"{svc}: {count}" for svc, count in sorted(service_counts.items())),
        "- Region breakdown: "
        + ", ".join(f"{region}: {count}" for region, count in sorted(region_counts.items())),
    ]

    overview = (
        "Correlating cloud spend anomalies with security signals surfaces cost events that are actually risky. "
        "This framework links cost spikes to findings and IAM risks, scores them, and explains what to do next."
    )

    methodology = (
        "- Inputs: /app/data/cost_anomalies.json, /app/data/security_findings.json, /app/data/asset_inventory.json, /app/data/cost_timeseries.csv, /app/data/iam_risks.json\n"
        "- Correlation: match account and region within +/-6h for security findings and -12h/+1h for IAM risks; "
        "prefer assets that share the project for enrichment. Linked events are time-sorted.\n"
        "- Scoring (0-100): cost impact (pct_change and current_cost, max 25 each) + environment/data sensitivity "
        "(max 25) + security severity/category (max 40, unknown severities default to 6) + IAM risk (max 20, unknown risk types use default weight)." \
        " Component scores are rounded to two decimals and exposed alongside drivers ordered by strength. Generated_at uses the latest anomaly timestamp for determinism.\n"
        "- Risk levels: CRITICAL >=85, HIGH >=65, MEDIUM >=40, else LOW. Primary driver reflects the strongest component with tie-break priority security > IAM > environment > cost."
    )

    high_section = (
        "The following anomalies have the strongest combined spend and security signals:\n"
        f"{render_high_risk_table(high_risk) if high_risk else 'No HIGH/CRITICAL anomalies.'}"
    )
    medlow_section = (
        "Medium/low anomalies show weaker or purely cost-driven signals. Investigate patterns by environment and service "
        "to decide whether to tighten guardrails or tune alerts.\n"
        "| ID | Level | Service | Region | Primary Driver |\n| --- | --- | --- | --- | --- |\n"
        + "\n".join(
            f"| {entry['anomaly_id']} | {entry['risk_level']} | {entry['service']} | {entry['region']} | {entry['primary_driver']} |"
            for entry in medium_low
        )
    )

    controls = [
        "Close critical and high findings in accounts tied to cost spikes.",
        "Lock down IAM roles linked to anomalies; remove wildcard permissions.",
        "Require change approvals and budgets for production workloads with restricted data.",
        "Enable anomaly detection for new regions and services and feed alerts to the SOC.",
    ]

    limitations = [
        "Asset-to-anomaly mapping uses project/account matches; resource-level mapping may refine accuracy.",
        "Generated_at uses input timestamps for determinism; real deployments could use execution time.",
        "Only static datasets are considered; no live cloud APIs are called.",
    ]

    report = [
        "# Cloud Cost Security Risk Framework — Results",
        "## Overview",
        overview,
        "## Methodology",
        methodology,
        "## Summary of Findings",
        "\n".join(summary_lines),
        "## High-Risk Anomalies",
        high_section,
        "## Medium and Low-Risk Anomalies",
        medlow_section,
        "## Recommended Controls and Next Steps",
        "\n".join(f"- {item}" for item in controls),
        "## Limitations and Assumptions",
        "\n".join(f"- {item}" for item in limitations),
    ]
    return "\n\n".join(report)


def main() -> None:
    anomalies, findings, assets, iam_risks = load_inputs()
    map_json = build_mapping(anomalies, findings, assets, iam_risks)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_DIR / "cost_security_map.json", "w", encoding="utf-8") as f:
        json.dump(map_json, f, indent=2)

    report = render_report(map_json, map_json["linked_anomaly_mappings"])
    (OUTPUT_DIR / "cost_security_report.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
PY

python3 /app/src/cost_security_mapper.py
