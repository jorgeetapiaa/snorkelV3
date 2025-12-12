# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest


APP_ROOT = Path("/app")
DATA_DIR = APP_ROOT / "data"
OUTPUT_DIR = APP_ROOT / "output"
ENGINE_PATH = APP_ROOT / "src" / "cost_security_mapper.py"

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
SEVERITY_DEFAULT = 6.0
CATEGORY_BONUS = {"data_access": 8.0, "iam": 6.0, "network": 5.0, "runtime": 5.0, "configuration": 3.0}
IAM_WEIGHT = {
    "privilege_escalation_path": 15.0,
    "excessive_permissions": 12.0,
    "anomalous_access_pattern": 10.0,
    "unused_access_keys": 6.0,
    "default": 8.0,
}


def _parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def _load_inputs() -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    with open(DATA_DIR / "cost_anomalies.json", "r", encoding="utf-8") as f:
        anomalies = json.load(f)
    with open(DATA_DIR / "security_findings.json", "r", encoding="utf-8") as f:
        findings = json.load(f)
    with open(DATA_DIR / "asset_inventory.json", "r", encoding="utf-8") as f:
        assets = json.load(f)
    with open(DATA_DIR / "iam_risks.json", "r", encoding="utf-8") as f:
        iam_risks = json.load(f)
    return anomalies, findings, assets, iam_risks


def _select_asset(anomaly: dict, assets: list[dict]) -> dict | None:
    candidates = [
        asset
        for asset in assets
        if asset.get("account_id") == anomaly["account_id"] and asset.get("project") == anomaly.get("project")
    ]
    if not candidates:
        return None

    def _sort_key(asset: dict) -> tuple[float, float, float, str]:
        env_score = ENV_WEIGHT.get(asset.get("environment"), 0.0)
        tags = asset.get("tags", {})
        data_score = DATA_CLASS_WEIGHT.get(tags.get("data_classification"), 0.0)
        criticality_score = CRITICALITY_WEIGHT.get(tags.get("business_criticality"), 0.0)
        return (-env_score, -data_score, -criticality_score, asset.get("resource_id", ""))

    return sorted(candidates, key=_sort_key)[0]


def _link_findings(anomaly: dict, findings: list[dict]) -> list[dict]:
    ts = _parse_ts(anomaly["timestamp"])
    start = ts - timedelta(hours=SECURITY_WINDOW_HOURS)
    end = ts + timedelta(hours=SECURITY_WINDOW_HOURS)
    linked = [
        finding
        for finding in findings
        if finding["account_id"] == anomaly["account_id"]
        and finding["region"] == anomaly["region"]
        and start <= _parse_ts(finding["timestamp"]) <= end
    ]
    return sorted(linked, key=lambda f: _parse_ts(f["timestamp"]))


def _link_iam(anomaly: dict, iam_risks: list[dict]) -> list[dict]:
    ts = _parse_ts(anomaly["timestamp"])
    start = ts - timedelta(hours=IAM_WINDOW_BEFORE_HOURS)
    end = ts + timedelta(hours=IAM_WINDOW_AFTER_HOURS)
    linked = [
        risk
        for risk in iam_risks
        if risk["account_id"] == anomaly["account_id"] and start <= _parse_ts(risk["timestamp"]) <= end
    ]
    return sorted(linked, key=lambda r: _parse_ts(r["timestamp"]))


def _cost_score(anomaly: dict) -> float:
    pct_component = min(25.0, abs(anomaly["pct_change"]) * 0.2)
    spend_component = min(25.0, anomaly["current_cost"] / 80.0)
    return pct_component + spend_component


def _environment_score(asset: dict | None) -> float:
    env_value = ENV_WEIGHT.get(asset["environment"], 8.0) if asset else 8.0
    tags = asset.get("tags", {}) if asset else {}
    data_value = DATA_CLASS_WEIGHT.get(tags.get("data_classification"), 0.0)
    criticality_value = CRITICALITY_WEIGHT.get(tags.get("business_criticality"), 0.0)
    return min(25.0, env_value + data_value + criticality_value)


def _security_score(findings: list[dict]) -> float:
    total = 0.0
    for finding in findings:
        severity = finding["severity"].upper()
        category = finding.get("category", "")
        total += SEVERITY_WEIGHT.get(severity, SEVERITY_DEFAULT) + CATEGORY_BONUS.get(category, 3.0)
    return min(40.0, total)


def _iam_score(risks: list[dict]) -> float:
    total = 0.0
    for risk in risks:
        total += IAM_WEIGHT.get(risk["risk_type"], IAM_WEIGHT["default"])
    return min(20.0, total)


def _risk_score(cost_score: float, env_score: float, security_score: float, iam_score: float) -> int:
    raw = min(100.0, cost_score + env_score + security_score + iam_score)
    return int(round(raw))


def _risk_level(score: int) -> str:
    if score >= 85:
        return "CRITICAL"
    if score >= 65:
        return "HIGH"
    if score >= 40:
        return "MEDIUM"
    return "LOW"


def _drivers(cost_score: float, env_score: float, security_score: float, iam_score: float) -> list[str]:
    candidates = [
        ("security_signal", security_score),
        ("iam_signal", iam_score),
        ("environment_signal", env_score),
        ("cost_signal", cost_score),
    ]
    priority = {"security_signal": 3, "iam_signal": 2, "environment_signal": 1, "cost_signal": 0}
    ordered = sorted(candidates, key=lambda item: (-item[1], -priority[item[0]]))
    return [name for name, _ in ordered]


def _component_scores(cost_score: float, env_score: float, security_score: float, iam_score: float) -> dict[str, float]:
    return {
        "cost": round(cost_score, 2),
        "environment": round(env_score, 2),
        "security": round(security_score, 2),
        "iam": round(iam_score, 2),
    }


def _primary_driver(cost_score: float, env_score: float, security_score: float, iam_score: float) -> str:
    candidates = [
        ("security_signal", security_score),
        ("iam_signal", iam_score),
        ("environment_signal", env_score),
        ("cost_signal", cost_score),
    ]
    priority = {"security_signal": 3, "iam_signal": 2, "environment_signal": 1, "cost_signal": 0}
    best = max(candidates, key=lambda item: (item[1], priority[item[0]]))
    return best[0]


def _expected_generated_at(anomalies: list[dict]) -> str:
    latest_ts = max(_parse_ts(anomaly["timestamp"]) for anomaly in anomalies)
    return latest_ts.isoformat().replace("+00:00", "Z")


@pytest.fixture(scope="module")
def outputs():
    """Run the mapper once and return the parsed outputs and raw text."""
    assert ENGINE_PATH.exists(), "Mapper entrypoint /app/src/cost_security_mapper.py is missing"
    result = subprocess.run(
        ["python3", str(ENGINE_PATH)],
        cwd=APP_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.fail(f"Mapper exited with {result.returncode}.\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}")

    map_path = OUTPUT_DIR / "cost_security_map.json"
    report_path = OUTPUT_DIR / "cost_security_report.md"
    assert map_path.exists(), "cost_security_map.json was not created"
    assert report_path.exists(), "cost_security_report.md was not created"

    map_json = json.loads(map_path.read_text(encoding="utf-8"))
    report_text = report_path.read_text(encoding="utf-8")
    return map_json, report_text


def test_mapping_matches_expected(outputs):
    """Cost-security mapping should reflect deterministic correlation, scoring, and enrichment."""
    map_json, _ = outputs
    anomalies, findings, assets, iam_risks = _load_inputs()
    assert map_json["anomalies_analyzed"] == len(anomalies)
    assert map_json["generated_at"] == _expected_generated_at(anomalies)
    assert map_json["framework_version"] == "v1"

    assert [entry["anomaly_id"] for entry in map_json["linked_anomaly_mappings"]] == [
        anomaly["anomaly_id"] for anomaly in anomalies
    ], "linked_anomaly_mappings should preserve input anomaly order"

    by_id = {entry["anomaly_id"]: entry for entry in map_json["linked_anomaly_mappings"]}
    assert set(by_id) == {anomaly["anomaly_id"] for anomaly in anomalies}

    for anomaly in anomalies:
        entry = by_id[anomaly["anomaly_id"]]
        asset = _select_asset(anomaly, assets)
        linked_findings = _link_findings(anomaly, findings)
        linked_iam = _link_iam(anomaly, iam_risks)

        env_score = _environment_score(asset)
        cost_score = _cost_score(anomaly)
        security_score = _security_score(linked_findings)
        iam_score = _iam_score(linked_iam)

        expected_score = _risk_score(cost_score, env_score, security_score, iam_score)
        expected_level = _risk_level(expected_score)
        expected_driver = _primary_driver(cost_score, env_score, security_score, iam_score)
        expected_drivers = _drivers(cost_score, env_score, security_score, iam_score)
        expected_components = _component_scores(cost_score, env_score, security_score, iam_score)

        assert entry["risk_score"] == expected_score
        assert entry["risk_level"] == expected_level
        assert entry["primary_driver"] == expected_driver
        assert entry["drivers"] == expected_drivers
        assert entry["component_scores"] == expected_components
        assert 0 <= entry["risk_score"] <= 100
        assert entry["risk_level"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
        assert entry["anomaly_timestamp"] == anomaly["timestamp"]
        assert entry["account_id"] == anomaly["account_id"]
        assert entry["project"] == anomaly["project"]
        assert entry["region"] == anomaly["region"]
        assert entry["service"] == anomaly["service"]
        assert entry["pct_change"] == anomaly["pct_change"]
        assert entry["direction"] == anomaly["direction"]
        assert entry["environment"] == (asset["environment"] if asset else None)
        expected_data_class = asset["tags"]["data_classification"] if asset else None
        assert entry["data_classification"] == expected_data_class

        assert [event["finding_id"] for event in entry["linked_security_events"]] == [
            finding["finding_id"] for finding in linked_findings
        ]
        assert [risk["risk_id"] for risk in entry["linked_iam_risks"]] == [
            risk["risk_id"] for risk in linked_iam
        ]

        assert len(entry["linked_security_events"]) == len(linked_findings)
        for event, finding in zip(entry["linked_security_events"], linked_findings):
            assert event["timestamp"] == finding["timestamp"]
            assert event["severity"] == finding["severity"]
            assert event["category"] == finding.get("category")
            assert event["service"] == finding.get("service")
            assert event["source"] == finding.get("source")

        assert len(entry["linked_iam_risks"]) == len(linked_iam)
        for risk_entry, risk in zip(entry["linked_iam_risks"], linked_iam):
            assert risk_entry["timestamp"] == risk["timestamp"]
            assert risk_entry["risk_type"] == risk["risk_type"]
            assert risk_entry["principal"] == risk["principal"]

        controls = entry["recommended_controls"]
        assert controls, f"{entry['anomaly_id']} missing recommended controls"
        assert len(controls) >= 2
        assert len(controls) == len(set(controls)), "Controls should be deduplicated"
        if linked_findings:
            assert any("finding" in c.lower() or "remediate" in c.lower() for c in controls), "Must address findings"
        if linked_iam:
            assert any("iam" in c.lower() or "principal" in c.lower() or "role" in c.lower() for c in controls), "Must address IAM risks"
        assert isinstance(entry["hypothesis"], str) and entry["hypothesis"].strip(), "Hypothesis must be present"
        sentences = [s for s in re.split(r"[.!?]+", entry["hypothesis"]) if s.strip()]
        assert 1 <= len(sentences) <= 3, "Hypothesis must be 1–3 sentences long"


def test_correlation_windows(outputs):
    """Security and IAM linking must respect account, region, and time windows."""
    map_json, _ = outputs
    by_id = {entry["anomaly_id"]: entry for entry in map_json["linked_anomaly_mappings"]}

    ca002 = by_id["CA-002"]
    assert not ca002["linked_security_events"], "CA-002 should not link findings beyond the ±6h window"
    assert ca002["linked_iam_risks"], "CA-002 should link IAM-002 within its window"

    ca004 = by_id["CA-004"]
    assert any(event["severity"] == "CRITICAL" for event in ca004["linked_security_events"])
    assert any(risk["risk_id"] == "IAM-003" for risk in ca004["linked_iam_risks"])

    ca003 = by_id["CA-003"]
    assert not ca003["linked_security_events"]
    assert not ca003["linked_iam_risks"]

    ca005 = by_id["CA-005"]
    assert any(event["finding_id"] == "SF-005" for event in ca005["linked_security_events"])
    assert any(risk["risk_id"] == "IAM-004" for risk in ca005["linked_iam_risks"])

    ca006 = by_id["CA-006"]
    assert not any(event["finding_id"] == "SF-006" for event in ca006["linked_security_events"]), "Out-of-window finding should be excluded"
    assert any(risk["risk_id"] == "IAM-005" for risk in ca006["linked_iam_risks"])

    ca007 = by_id["CA-007"]
    assert [event["finding_id"] for event in ca007["linked_security_events"]] == ["SF-007", "SF-008"]
    assert any(risk["risk_id"] == "IAM-006" for risk in ca007["linked_iam_risks"])

    ca008 = by_id["CA-008"]
    assert not ca008["linked_security_events"]
    assert not any(risk["risk_id"] == "IAM-007" for risk in ca008["linked_iam_risks"])


def test_report_structure_and_alignment(outputs):
    """Markdown report should follow the required sections and align with JSON results."""
    map_json, report = outputs
    lines = report.splitlines()
    assert lines[0].strip() == "# Cloud Cost Security Risk Framework — Results"
    for section in [
        "## Overview",
        "## Methodology",
        "## Summary of Findings",
        "## High-Risk Anomalies",
        "## Medium and Low-Risk Anomalies",
        "## Recommended Controls and Next Steps",
        "## Limitations and Assumptions",
    ]:
        assert any(line.strip().startswith(section) for line in lines), f"Missing section {section}"

    counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    for entry in map_json["linked_anomaly_mappings"]:
        counts[entry["risk_level"]] += 1

    for level, count in counts.items():
        assert str(count) in report, f"{level} count should appear in the report text"

    high_ids = [entry["anomaly_id"] for entry in map_json["linked_anomaly_mappings"] if entry["risk_level"] in {"HIGH", "CRITICAL"}]
    for anomaly_id in high_ids:
        assert anomaly_id in report, f"High-risk anomaly {anomaly_id} should be listed in the report"

    for filename in ["cost_anomalies.json", "security_findings.json", "asset_inventory.json", "cost_timeseries.csv", "iam_risks.json"]:
        assert filename in report, f"{filename} should be referenced in the methodology"

    assert "+/-6" in report.replace(" ", "") or "±6" in report, "Security correlation window must be documented"
    assert "12h" in report or "12 hour" in report, "IAM correlation window must be documented"
    assert "Service" in report and "Region" in report, "Report should summarize service and region patterns"
    assert "|" in report and "High-Risk" in report, "Report should include tables for high-risk anomalies"
    assert "Medium" in report and "Low" in report, "Report should discuss medium/low anomalies"


def test_outputs_are_deterministic(outputs):
    """Running the mapper twice should produce identical artifacts."""
    first_map, first_report = outputs
    rerun = subprocess.run(
        ["python3", str(ENGINE_PATH)],
        cwd=APP_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if rerun.returncode != 0:
        pytest.fail(f"Mapper rerun failed with {rerun.returncode}.\nSTDOUT: {rerun.stdout}\nSTDERR: {rerun.stderr}")

    map_path = OUTPUT_DIR / "cost_security_map.json"
    report_path = OUTPUT_DIR / "cost_security_report.md"
    second_map = json.loads(map_path.read_text(encoding="utf-8"))
    second_report = report_path.read_text(encoding="utf-8")

    assert second_map == first_map
    assert second_report == first_report
