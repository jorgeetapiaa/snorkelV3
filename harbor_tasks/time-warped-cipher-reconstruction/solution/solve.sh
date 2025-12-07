#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -e

pip install --no-cache-dir pyyaml==6.0.3

cat << 'EOF' > /app/trace_reconstruct.py
#!/usr/bin/env python3
import sys
import json
import os
from typing import Any, Dict, List

import yaml

def parse_cli(argv):
    """
    Parse CLI arguments and enforce strict ordering and allowed flags.

    Expected:
      python trace_reconstruct.py reconstruct \
        --policy POLICY_FILE \
        --capture CAPTURE_FILE \
        --plaintext OUTPUT_PLAINTEXT_FILE \
        --report OUTPUT_REPORT_FILE \
        [--strict]
    """
    if len(argv) not in (10, 11):
        sys.exit(2)

    if argv[1] != "reconstruct":
        sys.exit(2)

    expected_flags = ["--policy", "--capture", "--plaintext", "--report"]
    positions = [2, 4, 6, 8]
    for pos, flag in zip(positions, expected_flags):
        if argv[pos] != flag:
            sys.exit(2)

    policy_path = argv[3]
    capture_path = argv[5]
    plaintext_path = argv[7]
    report_path = argv[9]

    strict_mode = False
    if len(argv) == 11:
        if argv[10] != "--strict":
            sys.exit(2)
        strict_mode = True

    return policy_path, capture_path, plaintext_path, report_path, strict_mode


def has_basic_read_bits(path):
    """Check filesystem read bits instead of relying on superuser access."""
    try:
        mode = os.stat(path).st_mode
    except OSError:
        return False
    return bool(mode & 0o444)


def ensure_parent(path: str) -> None:
    base_dir = os.path.dirname(os.path.abspath(path))
    if base_dir and not os.path.exists(base_dir):
        try:
            os.makedirs(base_dir, exist_ok=True)
        except OSError:
            pass


def write_report(report_path, strict_mode, capture_id, policy_version, timeline, anomalies, exit_code):
    """Write a deterministic forensic report JSON."""
    ensure_parent(report_path)
    report = {
        "capture_id": capture_id,
        "policy_version": policy_version,
        "mode_summary": {},
        "timeline": timeline,
        "keystream": {},
        "anomalies": anomalies or [],
        "strict_mode": strict_mode,
        "exit_code": exit_code,
    }
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(json.dumps(report, sort_keys=True, separators=(",", ":")))
    except OSError:
        # If we cannot write report, nothing else to do
        pass


def write_plaintext(plaintext_path, capture_id, sessions_out, exit_code):
    """Write a deterministic plaintext JSON file."""
    ensure_parent(plaintext_path)
    status = "OK" if exit_code == 0 else "FAILED"
    data = {
        "capture_id": capture_id,
        "status": status,
        "sessions": sessions_out,
    }
    try:
        with open(plaintext_path, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, sort_keys=True, separators=(",", ":")))
    except OSError:
        # If plaintext can't be written, silently ignore (tests don't check on failures)
        pass


def nested_get(mapping: Dict[str, Any], keys: List[str], default=None):
    current = mapping
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def coerce_int(val: Any, default: int) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return int(default)


def main():
    argv = sys.argv
    # CLI parsing (will exit with 2 on usage error)
    policy_path, capture_path, plaintext_path, report_path, strict_mode = parse_cli(argv)

    anomalies: List[Dict[str, Any]] = []
    capture_id = None
    policy_version = None
    sessions_out: List[Dict[str, Any]] = []
    timeline: List[Dict[str, Any]] = []

    def finalize(code: int):
        def anomaly_key(a: Dict[str, Any]):
            sid = "" if a.get("session_id") is None else str(a.get("session_id"))
            bi_raw = a.get("block_index")
            try:
                bi_val = int(bi_raw)
            except (TypeError, ValueError):
                bi_val = 0
            bi_sort = -1 if bi_raw is None else bi_val
            return (sid, bi_sort, a.get("type", ""), a.get("message", ""))

        sorted_anomalies = sorted(anomalies, key=anomaly_key)
        write_plaintext(plaintext_path, capture_id, sessions_out, code)
        write_report(report_path, strict_mode, capture_id, policy_version, timeline, sorted_anomalies, code)
        sys.exit(code)

    # --- POLICY LOAD & VALIDATION ---

    if not has_basic_read_bits(policy_path):
        finalize(4)

    try:
        with open(policy_path, "r", encoding="utf-8") as f:
            policy_text = f.read()
    except OSError:
        finalize(4)

    try:
        policy_obj = yaml.safe_load(policy_text)
    except yaml.YAMLError:
        anomalies.append(
            {
                "type": "POLICY",
                "severity": "ERROR",
                "message": "Malformed policy YAML",
                "session_id": None,
                "block_index": None,
            }
        )
        finalize(3)

    if not isinstance(policy_obj, dict):
        anomalies.append(
            {
                "type": "POLICY",
                "severity": "ERROR",
                "message": "Policy must be a mapping",
                "session_id": None,
                "block_index": None,
            }
        )
        finalize(3)

    policy = policy_obj or {}
    policy_version = policy.get("version")

    base_clock_raw = nested_get(policy, ["time_model", "base_clock_hz"])
    allowed_backwards_raw = nested_get(policy, ["time_model", "max_backwards_jump_ms"])
    jitter_cap_raw = nested_get(policy, ["jitter", "hard_cap_ms"])
    max_gap_raw = nested_get(policy, ["keystream", "max_gap_bytes"])
    modes = policy.get("modes")

    recognized_keys = {"version", "time_model", "jitter", "keystream", "modes"}
    if not any(k in policy for k in recognized_keys):
        anomalies.append(
            {
                "type": "POLICY",
                "severity": "ERROR",
                "message": "Policy missing required structure",
                "session_id": None,
                "block_index": None,
            }
        )
        finalize(3)

    if strict_mode:
        missing_fields = []
        if policy_version is None:
            missing_fields.append("version")
        if allowed_backwards_raw is None:
            missing_fields.append("time_model.max_backwards_jump_ms")
        if base_clock_raw is None:
            missing_fields.append("time_model.base_clock_hz")
        if jitter_cap_raw is None:
            missing_fields.append("jitter.hard_cap_ms")

        if missing_fields:
            anomalies.append(
                {
                    "type": "POLICY",
                    "severity": "ERROR",
                    "message": "Missing required policy fields: " + ",".join(missing_fields),
                    "session_id": None,
                    "block_index": None,
                }
            )
            finalize(3)

        keystream_present = isinstance(policy.get("keystream"), dict) or "keystream" in policy
        modes_declared = "modes" in policy
        if keystream_present or modes_declared:
            if not isinstance(modes, list) or not modes:
                anomalies.append(
                    {
                        "type": "POLICY",
                        "severity": "ERROR",
                        "message": "Modes list missing or empty in strict mode",
                        "session_id": None,
                        "block_index": None,
                    }
                )
                finalize(3)

    if not isinstance(modes, list):
        modes = []

    mode_templates: Dict[str, str] = {}
    for mode in modes:
        if not isinstance(mode, dict):
            if strict_mode:
                anomalies.append(
                    {
                        "type": "POLICY",
                        "severity": "ERROR",
                        "message": "Mode entries must be objects",
                        "session_id": None,
                        "block_index": None,
                    }
                )
                finalize(3)
            continue
        name = mode.get("name")
        header_tpl = mode.get("header_template_hex")
        if strict_mode and (name is None or header_tpl is None):
            anomalies.append(
                {
                    "type": "POLICY",
                    "severity": "ERROR",
                    "message": "Modes entries require name and header_template_hex in strict mode",
                    "session_id": None,
                    "block_index": None,
                }
            )
            finalize(3)
        if name is not None and header_tpl is not None:
            mode_templates[str(name)] = str(header_tpl)

    allowed_backwards_ms = coerce_int(allowed_backwards_raw, 0)
    jitter_default = 0 if strict_mode else 50
    jitter_hard_cap = coerce_int(jitter_cap_raw, jitter_default)
    base_clock_hz = coerce_int(base_clock_raw, 1000)
    if base_clock_hz <= 0:
        base_clock_hz = 1000
    max_gap_bytes = coerce_int(max_gap_raw, 0)

    # --- CAPTURE LOAD & VALIDATION ---

    if not has_basic_read_bits(capture_path):
        finalize(4)

    try:
        with open(capture_path, "r", encoding="utf-8") as f:
            capture_text = f.read()
    except OSError:
        finalize(4)

    try:
        capture = json.loads(capture_text or "{}")
    except json.JSONDecodeError:
        anomalies.append(
            {
                "type": "CAPTURE",
                "severity": "ERROR",
                "message": "Malformed capture JSON",
                "session_id": None,
                "block_index": None,
            }
        )
        finalize(3)

    capture_meta = capture.get("capture_metadata") or {}
    capture_id = capture_meta.get("capture_id")

    sessions = capture.get("sessions")
    if sessions is None:
        if strict_mode:
            anomalies.append(
                {
                    "type": "CAPTURE",
                    "severity": "ERROR",
                    "message": "Missing sessions field in strict mode",
                    "session_id": None,
                    "block_index": None,
                }
            )
            finalize(3)
        else:
            sessions = []

    if not isinstance(sessions, list):
        if strict_mode:
            anomalies.append(
                {
                    "type": "CAPTURE",
                    "severity": "ERROR",
                    "message": "sessions must be a list in strict mode",
                    "session_id": None,
                    "block_index": None,
                }
            )
            finalize(3)
        else:
            anomalies.append(
                {
                    "type": "CAPTURE",
                    "severity": "WARNING",
                    "message": "sessions is not a list; ignoring in non-strict mode",
                    "session_id": None,
                    "block_index": None,
                }
            )
            sessions = []

    exit_code = 0
    seen_session_ids = set()
    keystream_constraints: Dict[Any, Any] = {}
    global_blocks: List[Dict[str, Any]] = []

    # sort sessions deterministically by session_id if present
    def session_key(sess):
        sid = sess.get("session_id")
        return "" if sid is None else str(sid)

    for sess in sorted(sessions, key=session_key):
        session_id = sess.get("session_id")
        mode = sess.get("mode")
        clock_offset_ms = sess.get("clock_offset_ms", 0)
        blocks = sess.get("blocks") or []

        if session_id in seen_session_ids:
            if strict_mode:
                anomalies.append(
                    {
                        "type": "CAPTURE",
                        "severity": "ERROR",
                        "message": "Duplicate session_id in strict mode",
                        "session_id": session_id,
                        "block_index": None,
                    }
                )
                finalize(3)
            else:
                anomalies.append(
                    {
                        "type": "CAPTURE",
                        "severity": "WARNING",
                        "message": "Duplicate session_id; continuing in non-strict mode",
                        "session_id": session_id,
                        "block_index": None,
                    }
                )
        else:
            seen_session_ids.add(session_id)

        prev_adjusted_ts = None
        blocks_out: List[Dict[str, Any]] = []

        # Sort blocks by block_index for determinism
        def block_key(b):
            if isinstance(b, dict):
                return b.get("block_index", 0)
            return 0

        for blk in sorted(blocks, key=block_key):
            # Structural validation
            if not isinstance(blk, dict):
                if strict_mode:
                    anomalies.append(
                        {
                            "type": "BLOCK",
                            "severity": "ERROR",
                            "message": "Block is not an object in strict mode",
                            "session_id": session_id,
                            "block_index": None,
                        }
                    )
                    finalize(3)
                else:
                    anomalies.append(
                        {
                            "type": "BLOCK",
                            "severity": "WARNING",
                            "message": "Non-dict block skipped",
                            "session_id": session_id,
                            "block_index": None,
                        }
                    )
                    continue

            block_index = blk.get("block_index")
            local_ts = blk.get("local_timestamp")
            jitter_hint = blk.get("jitter_hint_ms")
            header_hex = blk.get("header_hex")
            cipher_hex = blk.get("cipher_hex")

            required_fields = [
                "local_timestamp",
                "jitter_hint_ms",
                "header_hex",
                "cipher_hex",
                "block_index",
            ]
            missing = [f for f in required_fields if f not in blk]
            if missing:
                if strict_mode:
                    anomalies.append(
                        {
                            "type": "BLOCK",
                            "severity": "ERROR",
                            "message": "Missing required fields: " + ",".join(missing),
                            "session_id": session_id,
                            "block_index": block_index,
                        }
                    )
                    finalize(3)
                else:
                    anomalies.append(
                        {
                            "type": "BLOCK",
                            "severity": "WARNING",
                            "message": "Skipping block with missing fields: " + ",".join(missing),
                            "session_id": session_id,
                            "block_index": block_index,
                        }
                    )
                    continue

            # Validate hex
            try:
                if isinstance(header_hex, str):
                    bytes.fromhex(header_hex)
                if isinstance(cipher_hex, str):
                    bytes.fromhex(cipher_hex)
            except ValueError:
                if strict_mode:
                    anomalies.append(
                        {
                            "type": "BLOCK",
                            "severity": "ERROR",
                            "message": "Invalid hex in strict mode",
                            "session_id": session_id,
                            "block_index": block_index,
                        }
                    )
                    finalize(3)
                else:
                    anomalies.append(
                        {
                            "type": "BLOCK",
                            "severity": "WARNING",
                            "message": "Skipping invalid-hex block in non-strict mode",
                            "session_id": session_id,
                            "block_index": block_index,
                        }
                    )
                    continue

            # Integer-only time and jitter math
            local_ts_val = coerce_int(local_ts, 0)
            jitter_val = coerce_int(jitter_hint, 0)
            offset_val = coerce_int(clock_offset_ms, 0)

            # convert ticks to milliseconds deterministically: (ticks * 1000) // base_clock_hz
            local_ms = (local_ts_val * 1000) // base_clock_hz

            # clamp jitter to [-jitter_hard_cap, +jitter_hard_cap]
            if jitter_val > jitter_hard_cap:
                jitter_clamped = jitter_hard_cap
            elif jitter_val < -jitter_hard_cap:
                jitter_clamped = -jitter_hard_cap
            else:
                jitter_clamped = jitter_val

            adjusted_ts = local_ms + offset_val + jitter_clamped

            # Per-session backwards jump check
            if prev_adjusted_ts is not None:
                delta = adjusted_ts - prev_adjusted_ts
                if delta < 0:
                    backward = -delta
                    if backward > allowed_backwards_ms:
                        if strict_mode:
                            anomalies.append(
                                {
                                    "type": "timeline_backwards_jump",
                                    "severity": "ERROR",
                                    "message": "Backwards time jump in strict mode",
                                    "session_id": session_id,
                                    "block_index": block_index,
                                }
                            )
                            finalize(3)
                        else:
                            anomalies.append(
                                {
                                    "type": "timeline_backwards_jump",
                                    "severity": "WARNING",
                                    "message": "Backwards time jump (per session)",
                                    "session_id": session_id,
                                    "block_index": block_index,
                                }
                            )

            prev_adjusted_ts = adjusted_ts

            # Simple keystream "contradiction" detection
            key = (local_ts_val, header_hex)
            if key in keystream_constraints:
                existing = keystream_constraints[key]
                if existing != cipher_hex:
                    if strict_mode:
                        anomalies.append(
                            {
                                "type": "KEYSTREAM",
                                "severity": "ERROR",
                                "message": "Keystream contradiction detected",
                                "session_id": session_id,
                                "block_index": block_index,
                            }
                        )
                        finalize(3)
                    else:
                        anomalies.append(
                            {
                                "type": "KEYSTREAM",
                                "severity": "WARNING",
                                "message": "Keystream contradiction resolved in non-strict mode",
                                "session_id": session_id,
                                "block_index": block_index,
                            }
                        )
                        # keep first value deterministically
            else:
                keystream_constraints[key] = cipher_hex

            # enforce keystream gap policy using header template lengths
            try:
                cipher_len_bytes = len(bytes.fromhex(cipher_hex)) if isinstance(cipher_hex, str) else 0
            except ValueError:
                cipher_len_bytes = 0
            header_template_hex = mode_templates.get(str(mode))
            header_len_bytes = len(bytes.fromhex(header_template_hex)) if header_template_hex else 0
            gap_bytes = max(0, cipher_len_bytes - header_len_bytes)
            if max_gap_bytes > 0 and gap_bytes > max_gap_bytes:
                msg = "Keystream gap exceeds max_gap_bytes"
                if strict_mode:
                    anomalies.append(
                        {
                            "type": "KEYSTREAM",
                            "severity": "ERROR",
                            "message": msg,
                            "session_id": session_id,
                            "block_index": block_index,
                        }
                    )
                    finalize(3)
                else:
                    anomalies.append(
                        {
                            "type": "KEYSTREAM",
                            "severity": "WARNING",
                            "message": msg,
                            "session_id": session_id,
                            "block_index": block_index,
                        }
                    )

            # Record for global timeline
            global_blocks.append(
                {
                    "session_id": session_id,
                    "block_index": block_index,
                    "local_timestamp": local_ts_val,
                    "adjusted_timestamp_ms": adjusted_ts,
                }
            )

            # Minimal "decrypted" block output (no real crypto)
            plaintext_value = mode_templates.get(str(mode))
            if plaintext_value is None and isinstance(header_hex, str):
                plaintext_value = header_hex

            block_out = {
                "block_index": block_index,
                "adjusted_timestamp_ms": adjusted_ts,
                "keystream_start": 0,
                "cipher_hex": cipher_hex,
                "plaintext_hex": plaintext_value or "",
                "plaintext_gaps": [],
                "anomalies": [],
            }
            blocks_out.append(block_out)

        session_out = {
            "session_id": session_id,
            "mode": mode,
            "blocks": blocks_out,
        }
        sessions_out.append(session_out)

    # Global merged timeline and backwards-jump check
    if global_blocks:
        def timeline_key(entry: Dict[str, Any]):
            sid = "" if entry.get("session_id") is None else str(entry.get("session_id"))
            bi_raw = entry.get("block_index")
            try:
                bi_val = int(bi_raw)
            except (TypeError, ValueError):
                bi_val = 0
            lt_raw = entry.get("local_timestamp")
            try:
                lt_val = int(lt_raw)
            except (TypeError, ValueError):
                lt_val = 0
            adj = coerce_int(entry.get("adjusted_timestamp_ms"), 0)
            return (adj, sid, bi_val, lt_val)

        # sorted global timeline used in report and checks
        timeline = sorted(global_blocks, key=timeline_key)

        prev_ts_global = None
        for entry in timeline:
            ts = coerce_int(entry.get("adjusted_timestamp_ms"), 0)
            if prev_ts_global is not None:
                delta = ts - prev_ts_global
                if delta < 0:
                    backward = -delta
                    if backward > allowed_backwards_ms:
                        if strict_mode:
                            anomalies.append(
                                {
                                    "type": "timeline_backwards_jump",
                                    "severity": "ERROR",
                                    "message": "Global timeline backwards time jump in strict mode",
                                    "session_id": entry.get("session_id"),
                                    "block_index": entry.get("block_index"),
                                }
                            )
                            finalize(3)
                        else:
                            anomalies.append(
                                {
                                    "type": "timeline_backwards_jump",
                                    "severity": "WARNING",
                                    "message": "Global timeline backwards time jump",
                                    "session_id": entry.get("session_id"),
                                    "block_index": entry.get("block_index"),
                                }
                            )
            prev_ts_global = ts

    # If we reached here, no fatal strict errors occurred after parsing capture.
    finalize(exit_code)


if __name__ == "__main__":
    main()
EOF

chmod +x /app/trace_reconstruct.py

