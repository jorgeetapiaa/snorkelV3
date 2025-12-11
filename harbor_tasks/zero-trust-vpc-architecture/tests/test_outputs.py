from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

APP_ROOT = Path(os.getenv("APP_ROOT", "/app"))
DATA_DIR = APP_ROOT / "data"
OUTPUT_DIR = APP_ROOT / "output"
ENFORCER_PATH = APP_ROOT / "src" / "zero_trust_enforcer.py"
EXPECTED_HASHES = {
    "runtime_events.json": "c7ce71648a79db8d1dd14d3fc8ec4f6ed51c67b0f0e5522871e01efeea9e32ab",
    "storage_access.log": "50f109d1097d646cfe86efdc36ecfefbbd3f43fce97e5f994095370bd85c251d",
    "traffic_flows.log": "ddf16b7b87c8610ce5987c28e39f7814c01ab0a283b78bd4e140b6d476e747b6",
    "vpc_config.json": "670fa72adccc848718ef1121ba1891022b28bb0465b3918b5ca5d77418d2b659",
    "workload_identity_map.json": "a6ec5e89a4a21b4d6eb8912c87e897d5321231c6d5acb8d2523e63cd0fbcbcad",
}


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _load_inputs() -> dict[str, Any]:
    return {
        "vpc": json.loads((DATA_DIR / "vpc_config.json").read_text(encoding="utf-8")),
        "identity": json.loads((DATA_DIR / "workload_identity_map.json").read_text(encoding="utf-8")),
        "traffic": _load_jsonl(DATA_DIR / "traffic_flows.log"),
        "runtime": json.loads((DATA_DIR / "runtime_events.json").read_text(encoding="utf-8")),
        "storage": _load_jsonl(DATA_DIR / "storage_access.log"),
    }


def _severity_score(severity: str) -> int:
    return {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}.get(severity.lower(), 2)


def _priority(score: int) -> str:
    if score >= 6:
        return "critical"
    if score >= 4:
        return "high"
    if score >= 3:
        return "medium"
    return "low"


def _compute_expected_findings() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    data = _load_inputs()
    identity_map = {w["name"]: w["identity"] for w in data["identity"]["workloads"]}
    allowed_data = {
        w["name"]: {entry["resource"]: set(entry.get("actions", [])) for entry in w.get("data_access", [])}
        for w in data["identity"]["workloads"]
    }
    restricted_resources = set(data["vpc"]["data_boundaries"]["restricted_resources"])

    allowed_matrix = set()
    for rule in data["vpc"]["segmentation"]["allowed_east_west"]:
        for port in rule["ports"]:
            allowed_matrix.add(
                (rule["source_segment"], rule["dest_segment"], port, rule["via"])
            )
    blocked_pairs = {
        (rule["source_segment"], rule["dest_segment"])
        for rule in data["vpc"]["segmentation"]["blocked_pairs"]
    }

    expected: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    def add(category: str, workload: str, evidence: str, reason: str, severity: str, extra_bonus: int = 0) -> None:
        key = (category, workload, evidence)
        if key in seen:
            return
        seen.add(key)
        base = _severity_score(severity)
        bonus = 0
        if reason in {"identity_mismatch", "runtime_policy_violation", "restricted_data_access", "encryption_gap"}:
            bonus += 1
        if reason in {"blocked_pair", "not_in_allowed_matrix", "egress_not_through_gateway"}:
            bonus += 1
        score = base + bonus + extra_bonus
        prio = _priority(score)
        expected.append({
            "category": category,
            "workload": workload,
            "evidence": evidence,
            "reason": reason,
            "risk_score": score,
            "priority": prio,
            "severity": severity,
        })

    # Identity mismatches
    for flow in data["traffic"]:
        canonical = identity_map.get(flow["source"])
        if canonical and flow["source_identity"] != canonical:
            add(
                "identity",
                flow["source"],
                f"traffic_flows.log: {flow['source_identity']} -> {flow['dest']}:{flow['dest_port']}",
                "identity_mismatch",
                "high",
            )

    for event in data["runtime"]:
        canonical = identity_map.get(event["workload"])
        if canonical and event["identity"] != canonical:
            add(
                "identity",
                event["workload"],
                f"runtime_events.json: {event['workload']} ran as {event['identity']}",
                "identity_mismatch",
                "high",
            )

    # Network policy violations
    egress_gateway = data["vpc"]["egress"]["required_gateway"]
    allowed_destinations = set(data["vpc"]["egress"]["allow_destinations"])

    for flow in data["traffic"]:
        violation_reason = None
        if flow["direction"] == "east-west":
            pair = (flow["source_segment"], flow["dest_segment"])
            allowed = (pair[0], pair[1], flow["dest_port"], flow["via"]) in allowed_matrix
            blocked = pair in blocked_pairs
            if blocked:
                violation_reason = "blocked_pair"
            elif not allowed:
                violation_reason = "not_in_allowed_matrix"
        elif flow["direction"] == "egress":
            if flow.get("via") != egress_gateway or flow["dest"] not in allowed_destinations:
                violation_reason = "egress_not_through_gateway"

        if violation_reason:
            add(
                "network",
                flow["source"],
                f"traffic_flows.log: {flow['source']} -> {flow['dest']} via {flow['via']} ({violation_reason})",
                violation_reason,
                "high",
            )

    # Runtime violations
    runtime_flags = {"exec_shell", "package_install", "privilege_escalation"}
    runtime_counts: dict[tuple[str, str], int] = {}
    runtime_severity: dict[tuple[str, str], str] = {}
    for event in data["runtime"]:
        if event.get("phase") != "runtime" or event["event_type"] not in runtime_flags:
            continue
        key = (event["workload"], event["event_type"])
        runtime_counts[key] = runtime_counts.get(key, 0) + 1
        severity_label = "high" if event["severity"] == "high" else "medium"
        current = runtime_severity.get(key)
        if current is None or _severity_score(severity_label) > _severity_score(current):
            runtime_severity[key] = severity_label

    for (workload, event_type), count in runtime_counts.items():
        extra = (1 if event_type == "exec_shell" else 0) + (1 if count > 1 else 0)
        add(
            "runtime",
            workload,
            f"runtime_events.json: {event_type} in {workload}",
            "runtime_policy_violation",
            runtime_severity[(workload, event_type)],
            extra_bonus=extra,
        )

    # Data access violations
    for access in data["storage"]:
        resource = access["resource"]
        restricted = resource in restricted_resources or access.get("data_classification") == "restricted"
        if not restricted:
            continue
        allow_actions = allowed_data.get(access["actor"], {})
        encryption_ok = access.get("encryption_in_transit") and access.get("encryption_at_rest")
        reason = None
        if resource not in allow_actions or access.get("action") not in allow_actions.get(resource, set()):
            reason = "restricted_data_access"
        elif not encryption_ok:
            reason = "encryption_gap"
        if reason:
            add(
                "data",
                access["actor"],
                f"storage_access.log: {access['actor']} -> {resource}",
                reason,
                "high" if access.get("result") == "200" else "medium",
            )

    summary = {
        "total": len(expected),
        "by_category": {},
    }
    for finding in expected:
        summary["by_category"].setdefault(finding["category"], 0)
        summary["by_category"][finding["category"]] += 1

    return expected, summary


@pytest.fixture(scope="module")
def generated_outputs():
    if not ENFORCER_PATH.exists():
        pytest.fail("zero_trust_enforcer.py is missing")

    for name, expected in EXPECTED_HASHES.items():
        file_path = DATA_DIR / name
        digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
        assert digest == expected, f"Input data file {name} was modified"

    result = subprocess.run(
        ["python3", str(ENFORCER_PATH)],
        cwd=APP_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.fail(
            f"Enforcer exited with {result.returncode}.\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}"
        )

    controls_path = OUTPUT_DIR / "zero_trust_controls.json"
    findings_path = OUTPUT_DIR / "findings.json"
    remediation_path = OUTPUT_DIR / "remediation.md"

    for path in (controls_path, findings_path, remediation_path):
        assert path.exists(), f"Expected output missing: {path}"

    controls_text = controls_path.read_text(encoding="utf-8")
    findings_text = findings_path.read_text(encoding="utf-8")
    remediation_text = remediation_path.read_text(encoding="utf-8")

    controls = json.loads(controls_text)
    findings = json.loads(findings_text)

    return controls, findings, remediation_text, controls_text, findings_text


def test_controls_schema_valid(generated_outputs):
    controls, _, _, _, _ = generated_outputs
    allowed_layers = {"identity", "network", "runtime", "data"}
    allowed_methods = {"log-analysis", "runtime-sensor", "config-scan", "packet-capture", "synthetic-test"}
    allowed_frequencies = {"per-deploy", "per-request", "continuous", "hourly", "daily"}
    allowed_enforcers = {
        "service-mesh-policy",
        "security-group",
        "iam-condition",
        "egress-gateway",
        "opa-policy",
        "k8s-admission-webhook",
    }

    assert isinstance(controls, list), "zero_trust_controls.json must be a list"
    assert len(controls) >= 10, "At least 10 controls are required"

    for control in controls:
        for field in ("id", "layer", "scope", "description", "enforced_by", "verification"):
            assert field in control, f"Missing field {field} in control"
        assert control["layer"] in allowed_layers
        assert isinstance(control["enforced_by"], list) and control["enforced_by"], "enforced_by must be non-empty list"
        assert all(enforcer in allowed_enforcers for enforcer in control["enforced_by"])

        verification = control["verification"]
        for field in ("method", "signals", "frequency"):
            assert field in verification, f"Missing verification.{field}"
        assert verification["method"] in allowed_methods
        assert isinstance(verification["signals"], list) and verification["signals"], "signals must be non-empty"
        assert verification["frequency"] in allowed_frequencies

        if control["layer"] == "identity":
            assert control["id"].startswith("ZT-ID-"), "Identity control IDs must start with ZT-ID"
        if control["layer"] == "network":
            assert control["id"].startswith("ZT-NET-"), "Network control IDs must start with ZT-NET"
        if control["layer"] == "runtime":
            assert control["id"].startswith("ZT-RUN-"), "Runtime control IDs must start with ZT-RUN"
        if control["layer"] == "data":
            assert control["id"].startswith("ZT-DATA-"), "Data control IDs must start with ZT-DATA"


def test_controls_cover_layers_and_context(generated_outputs):
    controls, _, _, _, _ = generated_outputs
    layers_present = {c["layer"] for c in controls}
    assert {"identity", "network", "runtime", "data"}.issubset(layers_present)

    descriptions = " ".join(c.get("description", "") for c in controls).lower()
    scopes = " ".join(str(c.get("scope", "")) for c in controls).lower()

    assert "egress" in descriptions or "egress" in scopes, "Network controls should address egress/gateway"
    assert "mesh" in descriptions or "spiffe" in descriptions, "Identity controls should mention mesh identity enforcement"
    assert any(keyword in descriptions for keyword in ["shell", "exec", "privilege"]), "Runtime controls should mention process controls"
    assert any(keyword in descriptions for keyword in ["pii", "audit", "bucket", "data"]), "Data controls should mention sensitive data paths"


def test_controls_per_layer_and_usage(generated_outputs):
    controls, findings, _, _, _ = generated_outputs
    per_layer: dict[str, int] = {}
    for control in controls:
        per_layer[control["layer"]] = per_layer.get(control["layer"], 0) + 1
    for layer in ("identity", "network", "runtime", "data"):
        assert per_layer.get(layer, 0) >= 2, f"Expected at least 2 controls for layer {layer}"

    referenced_ids = {cid for finding in findings["findings"] for cid in finding["controls"]}
    control_ids = {c["id"] for c in controls}
    assert control_ids.issubset(referenced_ids), "Every control should be referenced by at least one finding"


def test_findings_match_expected(generated_outputs):
    _, findings, _, _, _ = generated_outputs
    expected_findings, expected_summary = _compute_expected_findings()
    assert expected_summary["total"] == 14, "Expected 14 findings with provided dataset"

    assert "findings" in findings and isinstance(findings["findings"], list), "findings.json must include a findings array"
    assert "summary" in findings, "findings.json must include a summary"
    assert findings["summary"] == expected_summary, "Findings summary should match computed counts"

    actual = findings["findings"]
    allowed_reasons = {
        "identity_mismatch",
        "blocked_pair",
        "not_in_allowed_matrix",
        "egress_not_through_gateway",
        "runtime_policy_violation",
        "restricted_data_access",
        "encryption_gap",
    }

    for finding in actual:
        for field in ("id", "category", "workload", "description", "severity", "evidence", "risk_score", "priority"):
            assert field in finding, f"Finding missing {field}"
        assert "reason" in finding, "Finding must include reason"
        assert finding["reason"] in allowed_reasons, f"Unexpected reason {finding['reason']}"
        assert isinstance(finding["evidence"], list) and finding["evidence"], "evidence must be a non-empty list"
        assert "controls" in finding, "Finding must include controls"
        assert isinstance(finding["controls"], list) and finding["controls"], "controls must be a non-empty list"

    for expected in expected_findings:
        matching = [f for f in actual if f["category"] == expected["category"] and f["workload"] == expected["workload"]]
        assert matching, f"Missing finding for {expected['category']} on {expected['workload']}"
        assert any(expected["evidence"] in evidence for m in matching for evidence in m["evidence"]), (
            f"Finding for {expected['workload']} should reference evidence '{expected['evidence']}'"
        )
        for m in matching:
            if expected["evidence"] in " ".join(m["evidence"]):
                assert m["risk_score"] == expected["risk_score"]
                assert m["priority"] == expected["priority"]
                break


def test_remediation_links_to_findings(generated_outputs):
    _, findings, remediation_text, _, _ = generated_outputs
    remediation_lower = remediation_text.lower()

    expected_keywords = [
        "legacy",
        "service mesh",
        "egress",
        "gateway",
        "pii",
        "audit",
        "shell",
    ]
    for keyword in expected_keywords:
        assert keyword in remediation_lower, f"Remediation should mention {keyword}"

    # Ensure remediation references at least one finding id
    assert any(f["id"] in remediation_text for f in findings["findings"]), "Remediation should tie back to findings"


def test_findings_reference_valid_controls(generated_outputs):
    controls, findings, _, _, _ = generated_outputs
    control_ids = {c["id"] for c in controls}
    prefixes = {
        "identity": "ZT-ID-",
        "network": "ZT-NET-",
        "runtime": "ZT-RUN-",
        "data": "ZT-DATA-",
    }
    for finding in findings["findings"]:
        for cid in finding["controls"]:
            assert cid in control_ids, f"Finding {finding['id']} references unknown control id {cid}"
            expected_prefix = prefixes.get(finding["category"])
            assert expected_prefix and cid.startswith(expected_prefix), (
                f"Finding {finding['id']} of category {finding['category']} must reference controls with prefix {expected_prefix}"
            )


def test_remediation_mentions_context_from_findings(generated_outputs):
    _, findings, remediation_text, _, _ = generated_outputs
    remediation_lower = remediation_text.lower()
    workloads = {f["workload"].lower() for f in findings["findings"]}
    assert any(w in remediation_lower for w in workloads), "Remediation should mention at least one affected workload"


def test_outputs_are_deterministic_on_rerun(generated_outputs):
    controls, findings, remediation, controls_text, findings_text = generated_outputs

    rerun = subprocess.run(
        ["python3", str(ENFORCER_PATH)],
        cwd=APP_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if rerun.returncode != 0:
        pytest.fail(
            f"Enforcer rerun exited with {rerun.returncode}.\nSTDOUT: {rerun.stdout}\nSTDERR: {rerun.stderr}"
        )

    new_controls_text = (OUTPUT_DIR / "zero_trust_controls.json").read_text(encoding="utf-8")
    new_findings_text = (OUTPUT_DIR / "findings.json").read_text(encoding="utf-8")
    new_remediation_text = (OUTPUT_DIR / "remediation.md").read_text(encoding="utf-8")

    assert new_controls_text == controls_text
    assert json.loads(new_controls_text) == controls
    assert new_findings_text == findings_text
    assert json.loads(new_findings_text) == findings
    assert new_remediation_text == remediation
