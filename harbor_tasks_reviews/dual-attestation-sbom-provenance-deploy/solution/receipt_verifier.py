#!/usr/bin/env python3
"""Verify key fingerprint, deploy_receipt signature, sbom/provenance signatures, receipt hashes + deployed paths, and replay window (24h)."""
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RECEIPT_PATH = Path("/app/deploy_receipt")
RECEIPT_SIG = Path("/app/deploy_receipt.sig")
RESULT_PATH = Path("/app/verification_result.json")
SBOM_PATH = Path("/app/sbom.json")
SBOM_SIG = Path("/app/sbom.json.sig")
PROVENANCE_PATH = Path("/app/provenance.json")
PROVENANCE_SIG = Path("/app/provenance.json.sig")
DEPLOYED = Path("/app/deployed")
PUBKEY = Path("/app/keys/signing.pub")
FINGERPRINT_FILE = Path("/app/keys/signing.pub.fingerprint")
CURRENT_TIME_FILE = Path("/app/current_time.txt")
RECEIPT_MAX_AGE_HOURS = 24
METADATA_KEYS = {"version", "deploy_nonce", "sbom_sha256", "provenance_sha256", "deploy_timestamp_iso8601", "manifest_sha256", "manifest_sha512", "build_output_file_count", "builder_id"}
RECEIPT_KEY_ORDER_BASE = ["version", "deploy_nonce", "sbom_sha256", "provenance_sha256", "deploy_timestamp_iso8601", "manifest_sha256", "manifest_sha512", "build_output_file_count"]


def verify_fingerprint():
    if not FINGERPRINT_FILE.is_file():
        sys.exit(1)
    r = subprocess.run(
        ["openssl", "rsa", "-pubin", "-in", str(PUBKEY), "-outform", "DER"],
        capture_output=True, timeout=5, cwd="/app",
    )
    if r.returncode != 0:
        sys.exit(1)
    computed = hashlib.sha256(r.stdout).hexdigest().lower()
    expected = FINGERPRINT_FILE.read_text().strip().lower()
    if len(expected) != 64 or not all(c in "0123456789abcdef" for c in expected):
        sys.exit(1)
    if computed != expected:
        sys.exit(1)


def main():
    if not RECEIPT_PATH.is_file() or not RECEIPT_SIG.is_file() or not PUBKEY.is_file():
        sys.exit(1)
    if DEPLOYED.is_dir():
        for p in DEPLOYED.rglob("*"):
            if p.is_symlink():
                sys.exit(1)
    verify_fingerprint()
    r = subprocess.run(
        ["openssl", "dgst", "-sha256", "-verify", str(PUBKEY), "-signature", str(RECEIPT_SIG), str(RECEIPT_PATH)],
        capture_output=True, timeout=10, cwd="/app",
    )
    if r.returncode != 0:
        sys.exit(1)
    r = subprocess.run(
        ["openssl", "dgst", "-sha256", "-verify", str(PUBKEY), "-signature", str(SBOM_SIG), str(SBOM_PATH)],
        capture_output=True, timeout=10, cwd="/app",
    )
    if r.returncode != 0:
        sys.exit(1)
    r = subprocess.run(
        ["openssl", "dgst", "-sha256", "-verify", str(PUBKEY), "-signature", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
        capture_output=True, timeout=10, cwd="/app",
    )
    if r.returncode != 0:
        sys.exit(1)
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
    except json.JSONDecodeError:
        sys.exit(1)
    if receipt.get("version") != 1:
        sys.exit(1)
    nonce = receipt.get("deploy_nonce")
    if not isinstance(nonce, str) or len(nonce) != 64 or not all(c in "0123456789abcdef" for c in nonce.lower()):
        sys.exit(1)
    if nonce.lower() == "0" * 64:
        sys.exit(1)
    sbom_sha = receipt.get("sbom_sha256")
    prov_sha = receipt.get("provenance_sha256")
    if not isinstance(sbom_sha, str) or len(sbom_sha) != 64 or not isinstance(prov_sha, str) or len(prov_sha) != 64:
        sys.exit(1)
    if not RESULT_PATH.is_file():
        sys.exit(1)
    try:
        result = json.loads(RESULT_PATH.read_text())
    except json.JSONDecodeError:
        sys.exit(1)
    if result.get("valid") is not True:
        sys.exit(1)
    vr_sbom = result.get("sbom_sha256")
    vr_prov = result.get("provenance_sha256")
    if not isinstance(vr_sbom, str) or len(vr_sbom) != 64 or not isinstance(vr_prov, str) or len(vr_prov) != 64:
        sys.exit(1)
    if sbom_sha.lower() != vr_sbom.lower() or prov_sha.lower() != vr_prov.lower():
        sys.exit(1)
    ts = receipt.get("deploy_timestamp_iso8601")
    if not isinstance(ts, str) or not ts:
        sys.exit(1)
    try:
        deploy_dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        sys.exit(1)
    if CURRENT_TIME_FILE.is_file():
        try:
            current_str = CURRENT_TIME_FILE.read_text().strip()
            current_dt = datetime.fromisoformat(current_str.replace("Z", "+00:00"))
            if (current_dt - deploy_dt).total_seconds() > RECEIPT_MAX_AGE_HOURS * 3600:
                sys.exit(1)
        except (ValueError, TypeError):
            sys.exit(1)
    if hashlib.sha256(SBOM_PATH.read_bytes()).hexdigest().lower() != sbom_sha.lower():
        sys.exit(1)
    if hashlib.sha256(PROVENANCE_PATH.read_bytes()).hexdigest().lower() != prov_sha.lower():
        sys.exit(1)
    msha256 = receipt.get("manifest_sha256")
    if not isinstance(msha256, str) or len(msha256) != 64 or not all(c in "0123456789abcdef" for c in msha256.lower()):
        sys.exit(1)
    msha512 = receipt.get("manifest_sha512")
    if not isinstance(msha512, str) or len(msha512) != 128 or not all(c in "0123456789abcdef" for c in msha512.lower()):
        sys.exit(1)
    build_count = receipt.get("build_output_file_count")
    if not isinstance(build_count, int):
        sys.exit(1)
    try:
        provenance = json.loads(PROVENANCE_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        sys.exit(1)
    has_builder_id = "builder_id" in provenance and isinstance(provenance.get("builder_id"), str)
    if "builder_id" in receipt and not has_builder_id:
        sys.exit(1)
    if has_builder_id:
        if receipt.get("builder_id") != provenance.get("builder_id"):
            sys.exit(1)
    deployed_paths = {str(p.relative_to(DEPLOYED)).replace("\\", "/") for p in DEPLOYED.rglob("*") if p.is_file()}
    allowed_keys = set(RECEIPT_KEY_ORDER_BASE) | ({"builder_id"} if has_builder_id else set()) | deployed_paths
    if set(receipt.keys()) != allowed_keys:
        sys.exit(1)
    path_keys = [k for k in receipt if k not in RECEIPT_KEY_ORDER_BASE and k != "builder_id"]
    if path_keys != sorted(path_keys):
        sys.exit(1)
    if build_count != len(path_keys):
        sys.exit(1)
    expected_order = RECEIPT_KEY_ORDER_BASE + (["builder_id"] if has_builder_id else []) + sorted(path_keys)
    if list(receipt.keys()) != expected_order:
        sys.exit(1)
    canonical = "".join(p + "\0" + receipt[p] + "\n" for p in path_keys).encode("utf-8")
    if hashlib.sha256(canonical).hexdigest().lower() != msha256.lower():
        sys.exit(1)
    if hashlib.sha512(canonical).hexdigest().lower() != msha512.lower():
        sys.exit(1)
    hex_lower = set("0123456789abcdef")
    for key in receipt:
        if key in METADATA_KEYS:
            continue
        fp = DEPLOYED / key
        if not fp.is_file():
            sys.exit(1)
        expected = receipt[key]
        if not isinstance(expected, str) or len(expected) != 64:
            sys.exit(1)
        if expected != expected.lower() or not all(c in hex_lower for c in expected):
            sys.exit(1)
        if hashlib.sha256(fp.read_bytes()).hexdigest().lower() != expected:
            sys.exit(1)
    for f in DEPLOYED.rglob("*"):
        if f.is_file():
            rel = str(f.relative_to(DEPLOYED)).replace("\\", "/")
            if rel not in receipt:
                sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
