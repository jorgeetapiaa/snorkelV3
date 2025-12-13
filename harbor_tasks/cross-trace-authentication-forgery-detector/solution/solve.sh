#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.
#!/bin/bash
set -e

cat << 'EOF' > /app/auth_analysis.py
#!/usr/bin/env python3
import base64
import hashlib
import hmac
import re
import sys
import json
from pathlib import Path
import unicodedata

import yaml

# =========================================================
# Error helpers
# =========================================================

def fail_usage(msg: str) -> None:
    sys.stderr.write("USAGE_ERROR: " + msg + "\n")
    sys.exit(2)


def fail_structural(msg: str) -> None:
    # Structural / policy / log error
    sys.stderr.write(msg + "\n")
    sys.exit(3)


# =========================================================
# I/O helpers
# =========================================================

def json_dump(path: Path, obj) -> None:
    text = json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False)
    path.write_text(text, encoding="utf-8")


def load_yaml(path: Path):
    # POSIX readability check first (by permission bits)
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        fail_structural("Policy file not found")
    except Exception:
        fail_structural("Unable to stat policy file")

    if (mode & 0o444) == 0:
        fail_structural("Policy file unreadable")

    try:
        raw = path.read_text(encoding="utf-8")
    except Exception:
        fail_structural("Unable to read policy file")

    try:
        data = yaml.safe_load(raw)
    except Exception:
        fail_structural("Malformed YAML policy")

    return data


def validate_policy(p) -> None:
    if not isinstance(p, dict):
        fail_structural("Policy must be a dictionary")

    required = [
        ("timing", ["response_min_ms", "response_max_ms", "user_rhythm_tolerance_ms"]),
        ("entropy", ["min_token_entropy_bits"]),
        ("anomalies", ["max_allowed_structural_anomalies", "max_allowed_behavioral_anomalies"]),
        ("clustering", ["max_rhythm_distance", "max_token_structure_distance"]),
    ]

    # Reject extra top-level sections
    allowed_top = {section for section, _ in required}
    extra_keys = set(p.keys()) - allowed_top
    if extra_keys:
        fail_structural("Unexpected policy sections: " + ", ".join(sorted(extra_keys)))

    # Validate each required section
    for section, fields in required:
        sec_val = p.get(section)
        if not isinstance(sec_val, dict):
            fail_structural(f"Missing policy section: {section}")

        # Reject extra fields in each section
        extra_inner = set(sec_val.keys()) - set(fields)
        if extra_inner:
            fail_structural(
                f"Unexpected fields in section {section}: " +
                ", ".join(sorted(extra_inner))
            )

        # Validate required field types
        for f in fields:
            if f not in sec_val:
                fail_structural(f"Missing field in policy: {section}.{f}")
            v = sec_val[f]
            if not isinstance(v, (int, float)):
                fail_structural(f"Invalid field type in policy: {section}.{f}")


def load_logs(log_dir: Path):
    if not log_dir.exists() or not log_dir.is_dir():
        fail_structural("Logs directory not found")

    traces = []
    for file in sorted(log_dir.iterdir(), key=lambda p: p.name):
        if not file.name.endswith(".json"):
            # Ignore non-JSON files
            continue

        # POSIX readability check for logs
        mode = file.stat().st_mode
        if (mode & 0o444) == 0:
            fail_structural("Unreadable log file")

        try:
            raw = file.read_text(encoding="utf-8")
        except Exception:
            fail_structural("Unreadable log file")

        try:
            arr = json.loads(raw)
        except Exception:
            fail_structural("Malformed JSON log file")

        if not isinstance(arr, list):
            fail_structural("Log file must contain an array")

        for t in arr:
            if not isinstance(t, dict):
                fail_structural("Each trace must be an object")
            traces.append(t)

    return traces


# =========================================================
# Token v2 helpers (deterministic)
# =========================================================

_B64URL_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_NONCE_RE = re.compile(r"^[0-9a-f]{16}$")


def _b64url_encode_nopad(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64url_decode_nopad(text: str) -> bytes:
    if not isinstance(text, str) or not text:
        raise ValueError("empty")
    if "=" in text or _B64URL_RE.fullmatch(text) is None:
        raise ValueError("invalid_alphabet")
    padded = text + ("=" * (-len(text) % 4))
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def _canonical_payload_bytes(payload_obj: dict) -> bytes:
    return json.dumps(
        payload_obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def _is_placeholder_user_hint(user_hint: str) -> bool:
    return user_hint == "unknown_user" or user_hint.startswith("unknown_user_")


def analyze_token_v2(norm: dict, policy: dict, seen_nonces_by_device: dict):
    """
    Implements instruction.md Section E (token v2 integrity & nonce replay).

    Returns:
      (report_dict, anomaly_detail_strings)
    """
    report = {
        "status": "not_v2",
        "nonce": None,
        "sig_valid": None,
        "payload_canonical": None,
        "payload_matches": None,
    }
    anomalies: list[str] = []

    token = norm.get("auth_token")
    if not isinstance(token, str) or not token.startswith("v2."):
        return report, anomalies

    parts = token.split(".")
    if len(parts) != 3 or parts[0] != "v2":
        report["status"] = "invalid"
        anomalies.append("invalid_token_format")
        return report, anomalies

    payload_b64 = parts[1]
    sig_b64 = parts[2]

    try:
        payload_bytes = _b64url_decode_nopad(payload_b64)
        sig_bytes = _b64url_decode_nopad(sig_b64)
    except Exception:
        report["status"] = "invalid"
        anomalies.append("invalid_token_format")
        return report, anomalies

    try:
        payload_text = payload_bytes.decode("utf-8")
        payload_obj = json.loads(payload_text)
    except Exception:
        report["status"] = "invalid"
        anomalies.append("invalid_token_payload")
        return report, anomalies

    if not isinstance(payload_obj, dict):
        report["status"] = "invalid"
        anomalies.append("invalid_token_payload")
        return report, anomalies

    expected_keys = {"u", "d", "ts", "c", "r", "n"}
    if set(payload_obj.keys()) != expected_keys:
        report["status"] = "invalid"
        anomalies.append("invalid_token_payload")
        return report, anomalies

    if (
        not isinstance(payload_obj["u"], str)
        or not isinstance(payload_obj["d"], str)
        or not isinstance(payload_obj["ts"], int)
        or not isinstance(payload_obj["c"], str)
        or not isinstance(payload_obj["r"], str)
        or not isinstance(payload_obj["n"], str)
        or _NONCE_RE.fullmatch(payload_obj["n"]) is None
    ):
        report["status"] = "invalid"
        anomalies.append("invalid_token_payload")
        return report, anomalies

    report["nonce"] = payload_obj["n"]

    canonical_bytes = _canonical_payload_bytes(payload_obj)
    payload_canonical = payload_bytes == canonical_bytes
    report["payload_canonical"] = payload_canonical
    if not payload_canonical:
        anomalies.append("non_canonical_token_payload")

    # Signature verification is always over canonical payload bytes.
    try:
        min_bits = int(policy["entropy"]["min_token_entropy_bits"])
        resp_min = int(policy["timing"]["response_min_ms"])
    except Exception:
        min_bits = 0
        resp_min = 0

    key_material = f"{min_bits}|{resp_min}|{norm.get('device_id','')}"
    key_bytes = hashlib.sha256(key_material.encode("utf-8")).digest()
    expected_sig = hmac.new(key_bytes, canonical_bytes, hashlib.sha256).digest()

    sig_valid = hmac.compare_digest(sig_bytes, expected_sig)
    report["sig_valid"] = sig_valid
    if not sig_valid:
        anomalies.append("invalid_token_signature")

    payload_matches = (
        payload_obj["u"] == norm.get("user_hint")
        and payload_obj["d"] == norm.get("device_id")
        and payload_obj["ts"] == norm.get("timestamp_ms")
        and payload_obj["c"] == norm.get("challenge")
        and payload_obj["r"] == norm.get("response")
    )
    report["payload_matches"] = payload_matches
    if not payload_matches:
        anomalies.append("token_payload_mismatch")

    # Cross-trace nonce replay detection (per device_id).
    dev = norm.get("device_id")
    if isinstance(dev, str) and dev:
        seen = seen_nonces_by_device.setdefault(dev, set())
        if payload_obj["n"] in seen:
            anomalies.append("replayed_nonce")
        else:
            seen.add(payload_obj["n"])

    report["status"] = "valid" if not anomalies else "invalid"
    return report, anomalies


def analyze_chain_commit(norm: dict, prev_chain_hash_by_device: dict, raw_trace: dict):
    """
    Implements instruction.md Section F (per-device commit hash chain).

    Returns:
      (chain_report_dict, anomaly_detail_strings)
    """
    chain_fp = {
        "status": "computed",
        "hash_b64url": None,
        "commit_present": False,
        "commit_matches": None,
    }
    anomalies: list[str] = []

    chain_payload = {
        "auth_token": norm.get("auth_token"),
        "challenge": norm.get("challenge"),
        "device_id": norm.get("device_id"),
        "response": norm.get("response"),
        "timestamp_ms": norm.get("timestamp_ms"),
        "trace_id": norm.get("trace_id"),
        "user_hint": norm.get("user_hint"),
    }
    chain_payload_bytes = json.dumps(
        chain_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")

    dev = norm.get("device_id")
    if not isinstance(dev, str) or not dev:
        dev = "unknown_device"

    prev = prev_chain_hash_by_device.get(dev, b"")
    input_bytes = prev + b"\n" + chain_payload_bytes
    chain_hash = hashlib.sha256(input_bytes).digest()
    prev_chain_hash_by_device[dev] = chain_hash

    chain_b64 = _b64url_encode_nopad(chain_hash)
    chain_fp["hash_b64url"] = chain_b64

    commit_value = None
    meta = raw_trace.get("metadata")
    if isinstance(meta, dict) and "commit" in meta:
        chain_fp["commit_present"] = True
        commit_value = meta.get("commit")

    if chain_fp["commit_present"]:
        ok = isinstance(commit_value, str) and commit_value == chain_b64
        chain_fp["commit_matches"] = ok
        if not ok:
            anomalies.append("commit_mismatch")

    return chain_fp, anomalies


# =========================================================
# Normalization & anomaly analysis
# =========================================================

def normalize_trace(raw: dict, default_trace_id: str):
    """
    Normalize a single trace and produce:
      - normalized_fields (without user_hint; handled later)
      - inferred_fields
      - structural_anomalies = {count, details}
      - behavioral_anomalies = {count, details} (initially zero)
      - has_structural_anomaly: bool
    """
    norm = {}
    inferred = {}
    structural = {"count": 0, "details": []}
    behavioral = {"count": 0, "details": []}

    # ----- trace_id (candidate, may be deduped later) -----
    tid = raw.get("trace_id")
    if isinstance(tid, str) and tid:
        norm_tid = tid
    else:
        norm_tid = default_trace_id
        inferred["trace_id"] = norm_tid
    norm["trace_id"] = norm_tid

    # ----- timestamp_ms (MANDATORY STRUCTURAL RULE) -----
    ts = raw.get("timestamp_ms")
    if isinstance(ts, int) and ts >= 0:
        norm["timestamp_ms"] = ts
    else:
        structural["count"] += 1
        if ts is None:
            structural["details"].append("missing_timestamp")
        elif not isinstance(ts, int):
            structural["details"].append("invalid_timestamp_type")
        else:  # ts < 0
            structural["details"].append("negative_timestamp")
        repaired_ts = 0
        norm["timestamp_ms"] = repaired_ts
        inferred["timestamp_ms"] = repaired_ts

    # ----- device_id -----
    dev = raw.get("device_id")
    if isinstance(dev, str) and dev:
        dev_norm = dev.lower()
        norm["device_id"] = dev_norm
    else:
        placeholder = f"unknown_device_{norm_tid}"
        norm["device_id"] = placeholder
        inferred["device_id"] = placeholder
        structural["count"] += 1
        structural["details"].append("missing_device_id")

    # ----- challenge -----
    ch = raw.get("challenge")
    if isinstance(ch, str) and ch:
        norm["challenge"] = ch
    else:
        placeholder = f"missing_challenge_{norm_tid}"
        norm["challenge"] = placeholder
        inferred["challenge"] = placeholder
        structural["count"] += 1
        structural["details"].append("missing_challenge")

    # ----- response -----
    resp = raw.get("response")
    if isinstance(resp, str) and resp:
        norm["response"] = resp
    else:
        placeholder = f"missing_response_{norm_tid}"
        norm["response"] = placeholder
        inferred["response"] = placeholder
        structural["count"] += 1
        structural["details"].append("missing_response")

    # ----- auth_token -----
    # Structural anomaly ONLY for missing/empty; length-based weakness is behavioral.
    tok = raw.get("auth_token")
    if not isinstance(tok, str) or not tok:
        structural["count"] += 1
        structural["details"].append("missing_auth_token")
        repaired = f"repaired_token_{norm_tid}"
        norm["auth_token"] = repaired
        inferred["auth_token"] = repaired
    else:
        # Keep original token; behavioral pass will check length.
        norm["auth_token"] = tok

    # ----- metadata (optional, but keep deterministic) -----
    meta = raw.get("metadata")
    if meta is None:
        norm["metadata"] = {}
    else:
        norm["metadata"] = meta

    return norm, inferred, structural, behavioral, (structural["count"] > 0)


def cluster_traces(normalized_traces):
    """
    Deterministic clustering: group by normalized user_hint.
    Returns:
      - cluster_map: user_hint -> cluster_id
    """
    groups = {}
    for t in normalized_traces:
        uh = t["normalized"].get("user_hint", "unknown_user")
        groups.setdefault(uh, []).append(t)

    cluster_ids = {}
    counter = 1
    for uh in sorted(groups.keys()):
        cid = f"group_{counter:04d}"
        counter += 1
        cluster_ids[uh] = cid

    return cluster_ids


# =========================================================
# MAIN
# =========================================================

def main(argv):
    # ------------------------------------------------------
    # CLI Parsing
    # ------------------------------------------------------
    if len(argv) != 7:
        fail_usage("Invalid invocation")

    sub = argv[0]
    flag1, policy_path, flag2, logs_path, flag3, out_path = argv[1:]

    if sub != "analyze":
        fail_usage("Missing 'analyze' subcommand")

    if flag1 != "--policy" or flag2 != "--logs" or flag3 != "--output":
        fail_usage("Flags must appear in order: --policy --logs --output")

    policy_file = Path(policy_path)
    logs_dir = Path(logs_path)
    out_dir = Path(out_path)

    # ------------------------------------------------------
    # POLICY LOADING + VALIDATION
    # ------------------------------------------------------
    policy = load_yaml(policy_file)
    validate_policy(policy)

    # ------------------------------------------------------
    # LOG LOADING
    # ------------------------------------------------------
    traces_raw = load_logs(logs_dir)

    # ------------------------------------------------------
    # NORMALIZATION (with deterministic trace_id inference)
    # ------------------------------------------------------
    normalized_traces = []
    for idx, raw in enumerate(traces_raw, start=1):
        default_tid = f"trace_{idx}"
        norm, inferred, structural, behavioral, has_structural = normalize_trace(raw, default_tid)
        normalized_traces.append(
            {
                "raw": raw,
                "trace_id": norm["trace_id"],
                "normalized": norm,
                "inferred": inferred,
                "structural": structural,
                "behavioral": behavioral,
                "has_structural_anomaly": has_structural,
                "fingerprint_comparison": {
                    "token_v2": {
                        "status": "skipped_structural" if has_structural else "not_v2",
                        "nonce": None,
                        "sig_valid": None,
                        "payload_canonical": None,
                        "payload_matches": None,
                    },
                    "chain": {
                        "status": "skipped_structural" if has_structural else "computed",
                        "hash_b64url": None,
                        "commit_present": False,
                        "commit_matches": None,
                    },
                    "rhythm": {
                        "status": "skipped_structural" if has_structural else "no_prev",
                        "delta_ms": None,
                        "in_range": None,
                        "outlier": None,
                    },
                },
            }
        )

    # ------------------------------------------------------
    # GLOBAL TRACE ID UNIQUENESS (append __dup_<k> to duplicates)
    # ------------------------------------------------------
    seen_ids = {}
    for t in normalized_traces:
        base_tid = t["trace_id"]
        count = seen_ids.get(base_tid, 0) + 1
        seen_ids[base_tid] = count
        if count == 1:
            final_tid = base_tid
        else:
            final_tid = f"{base_tid}__dup_{count}"
        t["trace_id"] = final_tid
        t["normalized"]["trace_id"] = final_tid
        # If a provided trace_id collides and gets renamed, record the final
        # name in inferred_fields["trace_id"].
        if final_tid != base_tid:
            raw_tid = t["raw"].get("trace_id")
            if isinstance(raw_tid, str) and raw_tid:
                t["inferred"]["trace_id"] = final_tid

    # ------------------------------------------------------
    # CROSS-TRACE user_hint INFERENCE FROM device_id
    # ------------------------------------------------------
    dev_to_hint = {}
    for t in normalized_traces:
        norm = t["normalized"]
        inferred = t["inferred"]
        raw = t["raw"]

        dev = norm.get("device_id")
        raw_uh = raw.get("user_hint")

        candidate_uh = None
        if isinstance(raw_uh, str):
            stripped = raw_uh.strip()
            if stripped:
                candidate_uh = unicodedata.normalize("NFKC", stripped).lower()

        if candidate_uh is not None:
            final_uh = candidate_uh
            if final_uh != raw_uh:
                inferred["user_hint"] = final_uh
        else:
            # Missing user_hint: inherit from prior device or fall back to unknown_user_<device>
            if isinstance(dev, str) and dev in dev_to_hint:
                final_uh = dev_to_hint[dev]
            else:
                if not isinstance(dev, str) or not dev:
                    dev_str = "unknown_device"
                else:
                    dev_str = dev
                final_uh = f"unknown_user_{dev_str}"
            inferred["user_hint"] = final_uh

        norm["user_hint"] = final_uh

        # Update device->hint map only for non-placeholder user_hints
        if isinstance(dev, str) and dev and final_uh and not _is_placeholder_user_hint(final_uh):
            dev_to_hint[dev] = final_uh

    # ------------------------------------------------------
    # BEHAVIORAL PATTERN CHECKS
    # ------------------------------------------------------
    max_sa = policy["anomalies"]["max_allowed_structural_anomalies"]
    max_ba = policy["anomalies"]["max_allowed_behavioral_anomalies"]

    # Threshold for challenge/response length mismatch, from clustering.max_rhythm_distance
    max_rhythm_distance = policy["clustering"]["max_rhythm_distance"]
    try:
        max_len_diff = int(max_rhythm_distance)
    except Exception:
        max_len_diff = 0
    if max_len_diff < 0:
        max_len_diff = 0

    # Minimum auth_token length from entropy.min_token_entropy_bits via ceil(bits/4)
    min_entropy_bits = policy["entropy"]["min_token_entropy_bits"]
    try:
        min_entropy_bits = int(min_entropy_bits)
    except Exception:
        min_entropy_bits = 0
    min_token_length = (min_entropy_bits + 3) // 4 if min_entropy_bits > 0 else 0

    # Establish per-user baseline device from normalized fields;
    # skip placeholders like "unknown_device_<trace_id>".
    device_baseline = {}
    for t in normalized_traces:
        if t["structural"]["count"] > 0:
            continue
        norm = t["normalized"]
        user = norm.get("user_hint", "unknown_user")
        dev = norm.get("device_id")
        if (
            user not in device_baseline
            and isinstance(dev, str)
            and dev
            and not dev.startswith("unknown_device_")
        ):
            device_baseline[user] = dev

    # Timestamp monotonicity and other behavioral anomalies, per user.
    seen_nonces_by_device = {}
    prev_chain_hash_by_device = {}
    chain_stats_by_device = {}
    first_user_by_device = {}
    last_ts_by_user = {}
    deltas_by_user = {}
    per_user_median_delta = {}
    for t in normalized_traces:
        # Behavioral anomalies (including token v2 checks) must not run when any structural anomaly exists.
        if t["has_structural_anomaly"]:
            continue

        norm = t["normalized"]
        beh = t["behavioral"]
        user = norm.get("user_hint", "unknown_user")
        dev = norm.get("device_id")
        ts = norm.get("timestamp_ms")

        # Device-to-user binding collision
        if isinstance(dev, str) and dev and isinstance(user, str) and user and not _is_placeholder_user_hint(user):
            bound = first_user_by_device.get(dev)
            if bound is None:
                first_user_by_device[dev] = user
            elif bound != user:
                beh["count"] += 1
                beh["details"].append("device_user_collision")

        # unseen_device anomaly: new device for same user (excluding unknown_device_* placeholders)
        base_dev = device_baseline.get(user)
        if (
            base_dev
            and isinstance(dev, str)
            and dev
            and dev != base_dev
            and not dev.startswith("unknown_device_")
        ):
            beh["count"] += 1
            beh["details"].append("unseen_device")

        # timestamp monotonicity per user (out_of_order_timestamp)
        if isinstance(ts, int):
            prev_ts = last_ts_by_user.get(user)
            if prev_ts is not None and ts < prev_ts:
                beh["count"] += 1
                beh["details"].append("out_of_order_timestamp")

            # Rhythm delta collection + range check (only for non-negative deltas)
            if prev_ts is None:
                t["fingerprint_comparison"]["rhythm"] = {
                    "status": "no_prev",
                    "delta_ms": None,
                    "in_range": None,
                    "outlier": None,
                }
            else:
                delta_ms = ts - prev_ts
                if delta_ms >= 0:
                    deltas_by_user.setdefault(user, []).append(delta_ms)
                    try:
                        resp_min = int(policy["timing"]["response_min_ms"])
                        resp_max = int(policy["timing"]["response_max_ms"])
                    except Exception:
                        resp_min = 0
                        resp_max = 0
                    in_range = (delta_ms >= resp_min) and (delta_ms <= resp_max)
                    t["fingerprint_comparison"]["rhythm"] = {
                        "status": "computed",
                        "delta_ms": int(delta_ms),
                        "in_range": bool(in_range),
                        "outlier": False,  # filled in after medians are computed
                    }
                    if not in_range:
                        beh["count"] += 1
                        beh["details"].append("response_time_out_of_range")
                else:
                    t["fingerprint_comparison"]["rhythm"] = {
                        "status": "computed",
                        "delta_ms": None,
                        "in_range": None,
                        "outlier": None,
                    }
            last_ts_by_user[user] = ts

        # challenge/response length mismatch -> length_mismatch
        ch = norm.get("challenge")
        resp = norm.get("response")
        if isinstance(ch, str) and isinstance(resp, str):
            diff = abs(len(ch) - len(resp))
            if diff > max_len_diff:
                beh["count"] += 1
                beh["details"].append("length_mismatch")

        # weak auth_token length -> weak_auth_token_length
        tok = norm.get("auth_token")
        if isinstance(tok, str) and min_token_length > 0 and len(tok) < min_token_length:
            beh["count"] += 1
            beh["details"].append("weak_auth_token_length")

        token_report, token_anoms = analyze_token_v2(norm, policy, seen_nonces_by_device)
        t["fingerprint_comparison"]["token_v2"] = token_report
        for a in token_anoms:
            beh["count"] += 1
            beh["details"].append(a)

        chain_fp, chain_anoms = analyze_chain_commit(norm, prev_chain_hash_by_device, t["raw"])
        t["fingerprint_comparison"]["chain"] = chain_fp
        for a in chain_anoms:
            beh["count"] += 1
            beh["details"].append(a)

        dev_key = dev if isinstance(dev, str) and dev else "unknown_device"
        st = chain_stats_by_device.setdefault(
            dev_key, {"total_traces": 0, "mismatched_commits": 0}
        )
        st["total_traces"] += 1
        if "commit_mismatch" in chain_anoms:
            st["mismatched_commits"] += 1

    # Deterministic per-user medians (lower median)
    for user, deltas in deltas_by_user.items():
        if deltas:
            sorted_d = sorted(deltas)
            per_user_median_delta[user] = int(sorted_d[(len(sorted_d) - 1) // 2])

    # Rhythm outlier pass (requires medians and full delta history)
    try:
        tolerance = int(policy["timing"]["user_rhythm_tolerance_ms"])
    except Exception:
        tolerance = 0
    if tolerance < 0:
        tolerance = 0

    for t in normalized_traces:
        if t["has_structural_anomaly"]:
            continue
        fp = t["fingerprint_comparison"]["rhythm"]
        if fp.get("status") != "computed" or fp.get("delta_ms") is None:
            continue
        user = t["normalized"].get("user_hint", "unknown_user")
        deltas = deltas_by_user.get(user, [])
        if len(deltas) < 3:
            fp["outlier"] = False
            continue
        median = per_user_median_delta.get(user)
        if median is None:
            fp["outlier"] = False
            continue
        delta_ms = int(fp["delta_ms"])
        is_outlier = abs(delta_ms - int(median)) > tolerance
        fp["outlier"] = bool(is_outlier)
        if is_outlier:
            t["behavioral"]["count"] += 1
            t["behavioral"]["details"].append("rhythm_outlier")

    # ------------------------------------------------------
    # CLUSTERING
    # ------------------------------------------------------
    cluster_map = cluster_traces(normalized_traces)

    # ------------------------------------------------------
    # CLASSIFICATION & OUTPUTS
    # ------------------------------------------------------
    out_dir.mkdir(parents=True, exist_ok=True)
    traces_dir = out_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)

    forged_count = 0    #
    total_count = len(normalized_traces)
    clusters_with_forged = set()

    # Per-trace JSON
    for t in normalized_traces:
        norm = t["normalized"]
        inferred = t["inferred"]
        cid = cluster_map.get(norm.get("user_hint", "unknown_user"), "group_0001")

        sa = t["structural"]["count"]
        ba = t["behavioral"]["count"]

        legitimacy = "legitimate"
        if sa > max_sa or ba > max_ba:
            legitimacy = "forged"
            forged_count += 1
            clusters_with_forged.add(cid)

        structural_anoms = {
            "count": sa,
            "details": list(t["structural"]["details"]),
        }
        behavioral_anoms = {
            "count": ba,
            "details": list(t["behavioral"]["details"]),
        }

        per_trace = {
            "cluster_id": cid,
            "legitimacy": legitimacy,
            "structural_anomalies": structural_anoms,
            "behavioral_anomalies": behavioral_anoms,
            "inferred_fields": inferred,
            "normalized_fields": norm,
            "fingerprint_comparison": t["fingerprint_comparison"],
        }

        filename = f"{t['trace_id']}.json"
        json_dump(traces_dir / filename, per_trace)

    # ------------------------------------------------------
    # TRUST MAP
    # ------------------------------------------------------
    clusters = []
    for uh, cid in sorted(cluster_map.items(), key=lambda x: x[1]):
        cluster_trs = [
            t for t in normalized_traces
            if cluster_map[t["normalized"].get("user_hint", "unknown_user")] == cid
        ]
        if cluster_trs:
            struct_sum = sum(t["structural"]["count"] for t in cluster_trs)
            behav_sum = sum(t["behavioral"]["count"] for t in cluster_trs)
            struct_ratio = struct_sum / len(cluster_trs)
            behav_ratio = behav_sum / len(cluster_trs)
        else:
            struct_ratio = 0.0
            behav_ratio = 0.0

        trust_score = max(
            0,
            100 - round(struct_ratio * 50) - round(behav_ratio * 50),
        )

        clusters.append(
            {
                "cluster_id": cid,
                "anomaly_ratios": {
                    "structural": struct_ratio,
                    "behavioral": behav_ratio,
                },
                "trust_score": trust_score,
            }
        )

    trust_map = {
        "clusters": clusters,
        "summary": {
            "total_clusters": len(clusters),
            "total_traces": total_count,
            "forged_traces": forged_count,
        },
    }
    json_dump(out_dir / "trust_map.json", trust_map)

    # ------------------------------------------------------
    # CHAIN REPORT
    # ------------------------------------------------------
    devices = []
    for dev in sorted(prev_chain_hash_by_device.keys()):
        final_hash = prev_chain_hash_by_device[dev]
        stats = chain_stats_by_device.get(dev, {"total_traces": 0, "mismatched_commits": 0})
        devices.append(
            {
                "device_id": dev,
                "total_traces": int(stats["total_traces"]),
                "mismatched_commits": int(stats["mismatched_commits"]),
                "final_chain_hash_b64url": _b64url_encode_nopad(final_hash),
            }
        )
    json_dump(out_dir / "chain_report.json", {"devices": devices})

    # ------------------------------------------------------
    # RHYTHM REPORT
    # ------------------------------------------------------
    users = []
    for user in sorted(per_user_median_delta.keys()):
        deltas = deltas_by_user.get(user, [])
        users.append(
            {
                "user_hint": user,
                "total_deltas": len(deltas),
                "median_delta_ms": int(per_user_median_delta[user]),
            }
        )
    json_dump(out_dir / "rhythm_report.json", {"users": users})

    # ------------------------------------------------------
    # INCIDENT REPORT
    # ------------------------------------------------------
    suspected = sorted(clusters_with_forged)

    incident = {
        "total_traces": total_count,
        "total_legitimate": total_count - forged_count,
        "total_forged": forged_count,
        "suspected_attack_clusters": suspected,
        "high_risk_devices": [],
        "narrative_summary": "Deterministic synthetic authentication analysis completed.",
    }
    json_dump(out_dir / "incident_report.json", incident)

    # ------------------------------------------------------
    # EXIT CODE
    # ------------------------------------------------------
    if forged_count > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main(sys.argv[1:])
EOF

chmod +x /app/auth_analysis.py
