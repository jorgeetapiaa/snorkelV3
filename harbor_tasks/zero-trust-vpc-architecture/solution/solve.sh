#!/bin/bash
set -euo pipefail

APP_ROOT="${APP_ROOT:-/app}"

mkdir -p "$APP_ROOT/src" "$APP_ROOT/output"

cat > "$APP_ROOT/src/zero_trust_enforcer.py" <<'PY'
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_ROOT = Path(os.getenv("APP_ROOT", "/app"))
DATA_DIR = APP_ROOT / "data"
OUTPUT_DIR = APP_ROOT / "output"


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


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_inputs() -> dict[str, Any]:
    return {
        "vpc": json.loads((DATA_DIR / "vpc_config.json").read_text(encoding="utf-8")),
        "identity": json.loads((DATA_DIR / "workload_identity_map.json").read_text(encoding="utf-8")),
        "traffic": _load_jsonl(DATA_DIR / "traffic_flows.log"),
        "runtime": json.loads((DATA_DIR / "runtime_events.json").read_text(encoding="utf-8")),
        "storage": _load_jsonl(DATA_DIR / "storage_access.log"),
    }


def compute_findings(data: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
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

    egress_gateway = data["vpc"]["egress"]["required_gateway"]
    allowed_destinations = set(data["vpc"]["egress"]["allow_destinations"])

    findings: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    def add_finding(category: str, workload: str, description: str, evidence: str, severity: str, reason: str, extra_bonus: int = 0) -> None:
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
        risk_score = base + bonus + extra_bonus
        priority = _priority(risk_score)
        controls_map = {
            "identity": ["ZT-ID-01", "ZT-ID-02"],
            "network": ["ZT-NET-01", "ZT-NET-02", "ZT-NET-03"],
            "runtime": ["ZT-RUN-01", "ZT-RUN-02"],
            "data": ["ZT-DATA-01", "ZT-DATA-02", "ZT-DATA-03"],
        }
        findings.append(
            {
                "id": f"F-{len(findings) + 1:03d}",
                "category": category,
                "workload": workload,
                "description": description,
                "severity": severity,
                "risk_score": risk_score,
                "priority": priority,
                "reason": reason,
                "evidence": [evidence],
                "controls": controls_map.get(category, []),
            }
        )

    # Identity mismatches
    for flow in data["traffic"]:
        canonical = identity_map.get(flow["source"])
        if canonical and flow["source_identity"] != canonical:
            add_finding(
                "identity",
                flow["source"],
                f"Observed identity {flow['source_identity']} deviates from canonical {canonical} on {flow['source']}",
                f"traffic_flows.log: {flow['source_identity']} -> {flow['dest']}:{flow['dest_port']}",
                "high",
                "identity_mismatch",
            )

    for event in data["runtime"]:
        canonical = identity_map.get(event["workload"])
        if canonical and event["identity"] != canonical and event.get("phase") == "runtime":
            add_finding(
                "identity",
                event["workload"],
                f"Runtime event used non-canonical identity {event['identity']} for {event['workload']}",
                f"runtime_events.json: {event['workload']} ran as {event['identity']}",
                "high",
                "identity_mismatch",
            )

    # Network violations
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
            add_finding(
                "network",
                flow["source"],
                f"{violation_reason.replace('_', ' ').title()}: {flow['source']} -> {flow['dest']} via {flow['via']}",
                f"traffic_flows.log: {flow['source']} -> {flow['dest']} via {flow['via']} ({violation_reason})",
                "high",
                violation_reason,
            )

    # Runtime violations
    runtime_flags = {
        "exec_shell": "Interactive shell",
        "package_install": "Package install",
        "privilege_escalation": "Privileged container",
    }
    runtime_counts: dict[tuple[str, str], int] = {}
    runtime_severity: dict[tuple[str, str], str] = {}
    runtime_details: dict[tuple[str, str], str] = {}
    for event in data["runtime"]:
        if event.get("phase") != "runtime" or event["event_type"] not in runtime_flags:
            continue
        key = (event["workload"], event["event_type"])
        runtime_counts[key] = runtime_counts.get(key, 0) + 1
        severity_label = "high" if event["severity"] == "high" else "medium"
        current_severity = runtime_severity.get(key)
        if current_severity is None or _severity_score(severity_label) > _severity_score(current_severity):
            runtime_severity[key] = severity_label
        runtime_details.setdefault(key, event.get("details", runtime_flags[event["event_type"]]))

    for (workload, event_type), count in runtime_counts.items():
        severity = runtime_severity[(workload, event_type)]
        extra = (1 if event_type == "exec_shell" else 0) + (1 if count > 1 else 0)
        add_finding(
            "runtime",
            workload,
            f"{runtime_flags[event_type]} detected: {runtime_details[(workload, event_type)]}",
            f"runtime_events.json: {event_type} in {workload}",
            severity,
            "runtime_policy_violation",
            extra_bonus=extra,
        )

    # Data violations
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
            severity = "high" if access.get("result") == "200" else "medium"
            add_finding(
                "data",
                access["actor"],
                f"Restricted resource {resource} accessed by {access['actor']} without allow-list/encryption guard",
                f"storage_access.log: {access['actor']} -> {resource}",
                severity,
                reason,
            )

    findings.sort(key=lambda f: (f["category"], f["workload"], f["evidence"]))

    summary: dict[str, Any] = {"total": len(findings), "by_category": {}}
    for finding in findings:
        summary["by_category"].setdefault(finding["category"], 0)
        summary["by_category"][finding["category"]] += 1

    return findings, summary


def build_controls() -> list[dict[str, Any]]:
    return [
        {
            "id": "ZT-ID-01",
            "layer": "identity",
            "scope": "payments-api",
            "description": "Enforce SPIFFE workload identity for payments-api and reject legacy IAM tokens inside the mesh.",
            "enforced_by": ["service-mesh-policy", "iam-condition"],
            "verification": {
                "method": "log-analysis",
                "signals": ["traffic_flows.identity_mismatch", "runtime_events.identity_mismatch"],
                "frequency": "continuous",
            },
        },
        {
            "id": "ZT-ID-02",
            "layer": "identity",
            "scope": "orders-db",
            "description": "Bind DB access to canonical SPIFFE IDs; deny iam:db-admin and other shared credentials.",
            "enforced_by": ["service-mesh-policy", "iam-condition"],
            "verification": {
                "method": "config-scan",
                "signals": ["spiffe_trust_domain_check"],
                "frequency": "per-deploy",
            },
        },
        {
            "id": "ZT-NET-01",
            "layer": "network",
            "scope": "prod-apps -> prod-data",
            "description": "Require service-mesh mTLS for app-to-DB traffic on 5432; block security-group bypasses.",
            "enforced_by": ["service-mesh-policy", "security-group"],
            "verification": {
                "method": "packet-capture",
                "signals": ["mtls_handshake_success", "mesh_policy_hits"],
                "frequency": "continuous",
            },
        },
        {
            "id": "ZT-NET-02",
            "layer": "network",
            "scope": "devtools/ops east-west",
            "description": "Deny devtools and ops segments reaching prod-apps/prod-data; isolate debug traffic from prod workloads.",
            "enforced_by": ["security-group"],
            "verification": {
                "method": "log-analysis",
                "signals": ["blocked_flow_count", "segment_violation_alerts"],
                "frequency": "continuous",
            },
        },
        {
            "id": "ZT-NET-03",
            "layer": "network",
            "scope": "all-egress",
            "description": "Force egress through the egress-gateway and trust-proxy allow-list; block NAT or direct metadata access.",
            "enforced_by": ["egress-gateway", "service-mesh-policy"],
            "verification": {
                "method": "synthetic-test",
                "signals": ["egress_gateway_route", "egress_allowlist_hits"],
                "frequency": "hourly",
            },
        },
        {
            "id": "ZT-RUN-01",
            "layer": "runtime",
            "scope": "prod workloads",
            "description": "Block interactive shells and package installs inside workloads; enforce via OPA admission and runtime sensors.",
            "enforced_by": ["opa-policy", "k8s-admission-webhook"],
            "verification": {
                "method": "runtime-sensor",
                "signals": ["exec_shell_attempts", "package_install_execs"],
                "frequency": "continuous",
            },
        },
        {
            "id": "ZT-RUN-02",
            "layer": "runtime",
            "scope": "ops/batch",
            "description": "Prevent privileged containers for reporting jobs; require constrained securityContext and audit runtime integrity.",
            "enforced_by": ["opa-policy", "k8s-admission-webhook"],
            "verification": {
                "method": "config-scan",
                "signals": ["privileged_flag", "seccomp_profile"],
                "frequency": "per-deploy",
            },
        },
        {
            "id": "ZT-DATA-01",
            "layer": "data",
            "scope": "s3://pii-dump",
            "description": "Restrict PII dump bucket to prod SPIFFE identities only; enforce IAM conditions with audit logging.",
            "enforced_by": ["iam-condition", "opa-policy"],
            "verification": {
                "method": "log-analysis",
                "signals": ["s3_access_logs", "iam_condition_eval"],
                "frequency": "continuous",
            },
        },
        {
            "id": "ZT-DATA-02",
            "layer": "data",
            "scope": "s3://payments-audit",
            "description": "Guard audit bucket with per-service accounts; alert on ops/reporting principals touching audit data.",
            "enforced_by": ["iam-condition", "service-mesh-policy"],
            "verification": {
                "method": "log-analysis",
                "signals": ["audit_bucket_access", "anomalous_identity_access"],
                "frequency": "daily",
            },
        },
        {
            "id": "ZT-DATA-03",
            "layer": "data",
            "scope": "s3://payments-db",
            "description": "Enforce encryption and allow-list checks for payments DB bucket; alert on missing TLS or unapproved principals.",
            "enforced_by": ["iam-condition", "opa-policy"],
            "verification": {
                "method": "config-scan",
                "signals": ["bucket_encryption_config", "iam_condition_eval"],
                "frequency": "per-deploy",
            },
        },
    ]


def render_remediation(findings: list[dict[str, Any]]) -> str:
    lines = ["# Zero-Trust Remediation Plan", ""]
    lines.append(
        "- Replace legacy IAM (legacy, db-admin) with SPIFFE service identities behind the service mesh; block tokens at admission and mesh policy."
    )
    lines.append(
        "- Force prod-apps -> prod-data traffic through mesh mTLS; remove security-group shortcuts and require the egress gateway + allowlist for all outbound paths."
    )
    lines.append(
        "- Deny devtools/ops east-west into prod; tighten security groups and mesh policy for debug nodes and enforce per-request verification."
    )
    lines.append(
        "- Block shell/exec and package installs with OPA + runtime sensors; disallow privileged containers for batch jobs and add synthetic probes for regression."
    )
    lines.append(
        "- Lock down PII/audit buckets with IAM conditions and bucket policies; alarm on ops/reporting identities accessing s3://pii-dump or s3://payments-audit."
    )
    lines.append(
        "- Enforce encryption at rest/in transit for s3://payments-db and alert when TLS is missing even for allowed identities."
    )

    if findings:
        lines.append("")
        lines.append("Findings addressed:")
        for finding in findings:
            lines.append(f"- {finding['id']}: {finding['description']}")

    return "\n".join(lines) + "\n"


def main() -> None:
    data = load_inputs()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    controls = build_controls()
    findings, summary = compute_findings(data)

    findings_payload = {"summary": summary, "findings": findings}

    (OUTPUT_DIR / "zero_trust_controls.json").write_text(
        json.dumps(controls, indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "findings.json").write_text(
        json.dumps(findings_payload, indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "remediation.md").write_text(
        render_remediation(findings), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
PY

python3 "$APP_ROOT/src/zero_trust_enforcer.py"
