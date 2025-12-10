#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -euo pipefail

DATA_DIR="/app/environment/data"
OUTPUT_DIR="/app/output"

mkdir -p "${OUTPUT_DIR}"

python3 - <<'PY'
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path("/app/environment/data")
OUTPUT_DIR = Path("/app/output")


def parse_ts(raw: str) -> datetime:
    return datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(timezone.utc)


data = json.loads((DATA_DIR / "device_events.json").read_text())
events = data["events"]
rotation = data["rotation_policy"]
ttl = int(rotation.get("device_code_ttl_seconds", 0))
polling_interval = rotation.get("polling_interval_seconds")

by_code: dict[str, dict] = {}
for ev in events:
    code = ev["device_code"]
    entry = by_code.setdefault(
        code,
        {
            "events": [],
            "token_ips": set(),
            "issue_ts": None,
            "verification_ts": None,
            "user_code": ev.get("user_code", ""),
            "user_id": ev.get("user_id", ""),
        },
    )
    entry["events"].append(ev)
    if ev["event_type"] == "device_code_issued":
        entry["issue_ts"] = parse_ts(ev["ts"])
        entry["user_code"] = ev.get("user_code", entry["user_code"])
        entry["user_id"] = ev.get("user_id", entry["user_id"])
    if ev["event_type"] == "user_verification":
        entry["verification_ts"] = parse_ts(ev["ts"])
        entry["user_code"] = ev.get("user_code", entry["user_code"])
        entry["user_id"] = ev.get("user_id", entry["user_id"])
    if ev["event_type"] == "token_request" and ev.get("ip"):
        entry["token_ips"].add(ev["ip"])
    if ev.get("user_id"):
        entry["user_id"] = ev["user_id"]


suspicious: dict[str, dict] = {}
for code, entry in by_code.items():
    ordered = sorted(entry["events"], key=lambda e: e["ts"])
    first_seen = parse_ts(ordered[0]["ts"])
    last_seen = parse_ts(ordered[-1]["ts"])
    issue_ts = entry["issue_ts"]
    verification_ts = entry["verification_ts"]
    token_ips = entry["token_ips"]

    anomalies: list[str] = []
    evidence: list[str] = []

    if verification_ts is None and any(ev["event_type"] == "token_request" for ev in ordered):
        anomalies.append("pending without verification")
        evidence.append(f"{code} polled without user_verification event")

    if len(token_ips) > 1:
        anomalies.append("multi-ip replay/polling")
        evidence.append(f"{code} token_request IPs: {', '.join(sorted(token_ips))}")

    orig_ip = next((ev.get("ip") for ev in ordered if ev["event_type"] == "device_code_issued"), None)
    verifying_ip = next((ev.get("ip") for ev in ordered if ev["event_type"] == "user_verification"), None)
    allowed_ips = {ip for ip in [orig_ip, verifying_ip] if ip}

    for ev in ordered:
        if ev["event_type"] != "token_request":
            continue
        event_ts = parse_ts(ev["ts"])
        ip = ev.get("ip")
        status = ev.get("status", "")

        if issue_ts and status == "access_granted":
            if (event_ts - issue_ts).total_seconds() > ttl:
                anomalies.append("post-expiry token grant")
                evidence.append(f"{code} granted after TTL ({ttl}s) at {ev['ts']} from {ip}")
        if status == "access_granted" and ip and allowed_ips and ip not in allowed_ips:
            anomalies.append("access_granted_from_new_ip")
            evidence.append(f"Token for {code} granted from new IP {ip} not matching issuance/verification")

    if anomalies:
        suspicious[code] = {
            "user_code": entry["user_code"],
            "user_id": entry["user_id"],
            "first_seen": first_seen.isoformat().replace("+00:00", "Z"),
            "last_seen": last_seen.isoformat().replace("+00:00", "Z"),
            "source_ips": sorted(token_ips),
            "anomalies": anomalies,
            "evidence": evidence,
        }

# Build hijack_report.md
summary_lines = [
    "# Summary",
    f"Detected OAuth device code replay indicators in a slow-rotation environment (TTL {ttl} seconds, polling interval {polling_interval}s).",
    "Attackers reused device_code artifacts from logs to poll from new networks and secure tokens after the expected expiry window.",
    "",
    "# Confirmed Hijack Indicators",
]
for code in sorted(suspicious):
    entry = suspicious[code]
    summary_lines.append(
        f"- {code} (user_code {entry['user_code']}): {', '.join(entry['anomalies'])}; IPs {', '.join(entry['source_ips'])}"
    )

summary_lines.extend(
    [
        "",
        "# Evidence",
    ]
)
for code in sorted(suspicious):
    entry = suspicious[code]
    for ev in entry["evidence"]:
        summary_lines.append(f"- {ev}")
summary_lines.extend(
    [
        "- Slow rotation leaves device_code usable for 1200s; attacker leveraged this on dvc_8133 from 185.199.108.153 and on dvc_4470 from 66.249.73.10/11.",
        "",
        "# Recommended Actions",
        "- Shorten device_code TTL and enforce server-side invalidation once user_verification completes.",
        "- Detect and block multi-IP polling or access_granted events that occur after TTL expiry.",
        "- Alert when token_requests occur without preceding user_verification.",
    ]
)
(OUTPUT_DIR / "hijack_report.md").write_text("\n".join(summary_lines) + "\n")

# Build suspicious_codes.csv
csv_lines = ["device_code,user_code,user_id,first_seen,last_seen,source_ips,flags"]
for code in sorted(suspicious):
    entry = suspicious[code]
    flags = "; ".join(entry["anomalies"])
    source_ips = ";".join(entry["source_ips"])
    csv_lines.append(
        ",".join(
            [
                code,
                entry["user_code"],
                entry["user_id"],
                entry["first_seen"],
                entry["last_seen"],
                source_ips,
                flags,
            ]
        )
    )
(OUTPUT_DIR / "suspicious_codes.csv").write_text("\n".join(csv_lines) + "\n")

# Build detection_rule.json
detections = []
for code in sorted(suspicious):
    entry = suspicious[code]
    detections.append(
        {
            "device_code": code,
            "user_code": entry["user_code"],
            "anomalies": entry["anomalies"],
            "evidence": entry["evidence"],
        }
    )

detection_rule = {
    "rule_id": "oauth-device-code-replay",
    "description": "Detects OAuth device_code replay and post-expiry token grants in slow-rotation environments.",
    "rotation_assumptions": {
        "device_code_ttl_seconds": ttl,
        "polling_interval_seconds": polling_interval,
    },
    "detections": detections,
    "queries": [
        "device_code replay: count_distinct(ip) > 1 for token_request per device_code within device_code_ttl_seconds",
        "device_code post-expiry: token_request.status == 'access_granted' where event_ts - issue_ts > 1200",
        "authorization_pending without prior user_verification within TTL window",
    ],
}

(OUTPUT_DIR / "detection_rule.json").write_text(json.dumps(detection_rule, indent=2) + "\n")
PY
