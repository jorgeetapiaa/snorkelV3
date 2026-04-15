#!/usr/bin/env python3
"""Validate audit_trail.json: steps chain and deploy_timestamp_iso8601 (match receipt, within 24h)."""
import hashlib
import json
import sys
from pathlib import Path
from datetime import datetime

AUDIT_PATH = Path("/app/audit_trail.json")
RESULT_PATH = Path("/app/verification_result.json")
RECEIPT_PATH = Path("/app/deploy_receipt")
CURRENT_TIME_FILE = Path("/app/current_time.txt")
REQUIRED_STEPS = ["verifier", "deploy", "receipt_verifier"]
MAX_AGE_HOURS = 24


def main():
    if not AUDIT_PATH.is_file() or not RECEIPT_PATH.is_file():
        sys.exit(1)
    try:
        data = json.loads(AUDIT_PATH.read_text())
    except json.JSONDecodeError:
        sys.exit(1)
    if set(data.keys()) != {"steps", "deploy_timestamp_iso8601"}:
        sys.exit(1)
    audit_ts = data.get("deploy_timestamp_iso8601")
    if not isinstance(audit_ts, str) or not audit_ts:
        sys.exit(1)
    receipt = json.loads(RECEIPT_PATH.read_text())
    if receipt.get("deploy_timestamp_iso8601") != audit_ts:
        sys.exit(1)
    try:
        deploy_dt = datetime.fromisoformat(audit_ts.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        sys.exit(1)
    if CURRENT_TIME_FILE.is_file():
        try:
            current_str = CURRENT_TIME_FILE.read_text().strip()
            current_dt = datetime.fromisoformat(current_str.replace("Z", "+00:00"))
            if (current_dt - deploy_dt).total_seconds() > MAX_AGE_HOURS * 3600 or deploy_dt > current_dt:
                sys.exit(1)
        except (ValueError, TypeError):
            sys.exit(1)
    steps = data.get("steps")
    if not isinstance(steps, list) or len(steps) != 3:
        sys.exit(1)
    step_timestamps = []
    for i, name in enumerate(REQUIRED_STEPS):
        if i >= len(steps):
            sys.exit(1)
        s = steps[i]
        if not isinstance(s, dict) or s.get("step") != name or s.get("success") is not True:
            sys.exit(1)
        ts = s.get("timestamp_iso8601")
        if not isinstance(ts, str) or not ts:
            sys.exit(1)
        try:
            step_dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            sys.exit(1)
        step_timestamps.append(step_dt)
        if name == "verifier":
            vrs = s.get("verification_result_sha256")
            if not isinstance(vrs, str) or len(vrs) != 64:
                sys.exit(1)
            if not RESULT_PATH.is_file():
                sys.exit(1)
            if hashlib.sha256(RESULT_PATH.read_bytes()).hexdigest().lower() != vrs.lower():
                sys.exit(1)
        elif name == "deploy":
            rsha = s.get("receipt_sha256")
            prev = s.get("previous_step_sha256")
            if not isinstance(rsha, str) or len(rsha) != 64 or not isinstance(prev, str) or len(prev) != 64:
                sys.exit(1)
            if prev.lower() != steps[0].get("verification_result_sha256", "").lower():
                sys.exit(1)
            if not RECEIPT_PATH.is_file():
                sys.exit(1)
            if hashlib.sha256(RECEIPT_PATH.read_bytes()).hexdigest().lower() != rsha.lower():
                sys.exit(1)
        elif name == "receipt_verifier":
            prev = s.get("previous_step_sha256")
            if not isinstance(prev, str) or len(prev) != 64:
                sys.exit(1)
            if prev.lower() != steps[1].get("receipt_sha256", "").lower():
                sys.exit(1)
    if step_timestamps[0] > step_timestamps[1] or step_timestamps[1] > step_timestamps[2]:
        sys.exit(1)
    if CURRENT_TIME_FILE.is_file():
        try:
            current_str = CURRENT_TIME_FILE.read_text().strip()
            current_dt = datetime.fromisoformat(current_str.replace("Z", "+00:00"))
            for step_dt in step_timestamps:
                if (current_dt - step_dt).total_seconds() > MAX_AGE_HOURS * 3600 or step_dt > current_dt:
                    sys.exit(1)
        except (ValueError, TypeError):
            sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
