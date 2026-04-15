#!/usr/bin/env python3
"""Verify key fingerprint, both attestation signatures, validity window, path normalization, component sort, consistency, and hashes."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

BUILD_OUT = Path("/app/build_output")
SBOM_PATH = Path("/app/sbom.json")
SBOM_SIG = Path("/app/sbom.json.sig")
PROVENANCE_PATH = Path("/app/provenance.json")
PROVENANCE_SIG = Path("/app/provenance.json.sig")
PUBKEY = Path("/app/keys/signing.pub")
FINGERPRINT_FILE = Path("/app/keys/signing.pub.fingerprint")
CURRENT_TIME_FILE = Path("/app/current_time.txt")
RESULT_PATH = Path("/app/verification_result.json")


def write_result(valid: bool, reason: str = None):
    out = {"valid": valid}
    if reason is not None:
        out["reason"] = reason
    RESULT_PATH.write_text(json.dumps(out, sort_keys=False))


def is_normalized_relative_path(rel: str) -> bool:
    if not rel or rel == ".":
        return False
    if rel.startswith("/") or rel.startswith("./"):
        return False
    if rel.endswith("/"):
        return False
    if ".." in rel or "//" in rel or "/./" in rel:
        return False
    return True


def verify_fingerprint():
    """Verify signing.pub fingerprint matches signing.pub.fingerprint."""
    if not FINGERPRINT_FILE.is_file():
        write_result(False, "missing key fingerprint file")
        sys.exit(1)
    r = subprocess.run(
        ["openssl", "rsa", "-pubin", "-in", str(PUBKEY), "-outform", "DER"],
        capture_output=True,
        timeout=5,
        cwd="/app",
    )
    if r.returncode != 0:
        write_result(False, "failed to read public key")
        sys.exit(1)
    computed = hashlib.sha256(r.stdout).hexdigest().lower()
    expected = FINGERPRINT_FILE.read_text().strip().lower()
    if len(expected) != 64 or not all(c in "0123456789abcdef" for c in expected):
        write_result(False, "invalid fingerprint file")
        sys.exit(1)
    if computed != expected:
        write_result(False, "key fingerprint mismatch")
        sys.exit(1)


def main():
    if not SBOM_PATH.is_file() or not PROVENANCE_PATH.is_file() or not PUBKEY.is_file():
        write_result(False, "missing attestation or public key")
        sys.exit(1)
    if not SBOM_SIG.is_file() or not PROVENANCE_SIG.is_file():
        write_result(False, "missing signature file")
        sys.exit(1)

    verify_fingerprint()

    r = subprocess.run(
        ["openssl", "dgst", "-sha256", "-verify", str(PUBKEY), "-signature", str(SBOM_SIG), str(SBOM_PATH)],
        capture_output=True, timeout=10, cwd="/app",
    )
    if r.returncode != 0:
        write_result(False, "sbom signature verification failed")
        sys.exit(1)
    r = subprocess.run(
        ["openssl", "dgst", "-sha256", "-verify", str(PUBKEY), "-signature", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
        capture_output=True, timeout=10, cwd="/app",
    )
    if r.returncode != 0:
        write_result(False, "provenance signature verification failed")
        sys.exit(1)

    try:
        sbom = json.loads(SBOM_PATH.read_text())
        provenance = json.loads(PROVENANCE_PATH.read_text())
    except json.JSONDecodeError:
        write_result(False, "invalid JSON")
        sys.exit(1)
    if set(sbom.keys()) != {"version", "components"}:
        write_result(False, "SBOM must have exactly keys version and components")
        sys.exit(1)
    ALLOWED_PROVENANCE_KEYS = {"version", "not_before", "not_after", "materials", "subject", "builder_id"}
    if set(provenance.keys()) - ALLOWED_PROVENANCE_KEYS:
        write_result(False, "provenance must only have keys version, not_before, not_after, materials, subject, builder_id")
        sys.exit(1)
    if sbom.get("version") != 1 or provenance.get("version") != 1:
        write_result(False, "version must be 1")
        sys.exit(1)

    for p in BUILD_OUT.rglob("*"):
        if p.is_symlink():
            write_result(False, "symlink in build_output")
            sys.exit(1)

    not_before = provenance.get("not_before")
    not_after = provenance.get("not_after")
    if not isinstance(not_before, str) or not isinstance(not_after, str):
        write_result(False, "provenance must have not_before and not_after")
        sys.exit(1)
    if not_before > not_after:
        write_result(False, "provenance not_before must not be after not_after")
        sys.exit(1)
    if not CURRENT_TIME_FILE.is_file():
        write_result(False, "current_time.txt required")
        sys.exit(1)
    now_str = CURRENT_TIME_FILE.read_text().strip()
    if not now_str:
        write_result(False, "current_time.txt is empty")
        sys.exit(1)
    if now_str < not_before:
        write_result(False, "current time is before not_before")
        sys.exit(1)
    if now_str > not_after:
        write_result(False, "current time is after not_after")
        sys.exit(1)

    comps = sbom.get("components")
    if not isinstance(comps, list):
        write_result(False, "SBOM must have components array")
        sys.exit(1)
    comp_paths = [c.get("path", "") for c in comps]
    if len(comp_paths) != len(set(comp_paths)):
        write_result(False, "components must not contain duplicate paths")
        sys.exit(1)
    sorted_comps = sorted(comps, key=lambda c: c.get("path", ""))
    if comps != sorted_comps:
        write_result(False, "components must be sorted by path")
        sys.exit(1)

    build_out_resolved = BUILD_OUT.resolve()
    sbom_set = set()
    for c in comps:
        if not isinstance(c, dict) or set(c.keys()) != {"path", "sha256"}:
            write_result(False, "component must have exactly path and sha256")
            sys.exit(1)
        p, h = c["path"], c["sha256"]
        if not p or not isinstance(p, str) or not p.strip():
            write_result(False, "component path must be non-empty")
            sys.exit(1)
        if len(h) != 64 or not isinstance(p, str):
            write_result(False, "invalid path or hash")
            sys.exit(1)
        if not is_normalized_relative_path(p):
            write_result(False, f"path not normalized: {p!r}")
            sys.exit(1)
        try:
            (BUILD_OUT / p).resolve().relative_to(build_out_resolved)
        except (ValueError, OSError):
            write_result(False, f"path escapes build_output: {p!r}")
            sys.exit(1)
        sbom_set.add((p, h.lower()))

    materials = provenance.get("materials")
    if not isinstance(materials, list):
        write_result(False, "provenance must have materials array")
        sys.exit(1)
    if len(materials) != len(comps):
        write_result(False, "materials length must match components")
        sys.exit(1)
    for i, m in enumerate(materials):
        if not isinstance(m, dict) or set(m.keys()) != {"path", "sha256"}:
            write_result(False, "material must have exactly path and sha256")
            sys.exit(1)
        p, h = m["path"], m["sha256"]
        if not p or not isinstance(p, str) or not p.strip():
            write_result(False, "material path must be non-empty")
            sys.exit(1)
        if len(h) != 64 or not isinstance(p, str):
            write_result(False, "invalid path or hash in materials")
            sys.exit(1)
        if not is_normalized_relative_path(p):
            write_result(False, f"path not normalized in materials: {p!r}")
            sys.exit(1)
        try:
            (BUILD_OUT / p).resolve().relative_to(build_out_resolved)
        except (ValueError, OSError):
            write_result(False, f"path escapes build_output: {p!r}")
            sys.exit(1)
        if p != comps[i]["path"] or h.lower() != comps[i]["sha256"].lower():
            write_result(False, "materials must be in same order as components (by path)")
            sys.exit(1)
    prov_set = set((m["path"], m["sha256"].lower()) for m in materials)
    if sbom_set != prov_set:
        write_result(False, "SBOM and provenance materials inconsistent")
        sys.exit(1)

    subject = provenance.get("subject")
    if not isinstance(subject, dict) or "digest" not in subject:
        write_result(False, "provenance subject must have digest")
        sys.exit(1)
    if set(subject.keys()) - {"name", "digest"}:
        write_result(False, "subject may only have name and digest")
        sys.exit(1)
    if "name" in subject and not isinstance(subject["name"], str):
        write_result(False, "subject.name must be a string")
        sys.exit(1)
    dig = subject.get("digest")
    if not isinstance(dig, dict) or "sha256" not in dig:
        write_result(False, "subject.digest must have sha256")
        sys.exit(1)
    if set(dig.keys()) - {"sha256", "sha512"}:
        write_result(False, "subject.digest may only have sha256 and sha512")
        sys.exit(1)
    expected_sbom_sha = hashlib.sha256(SBOM_PATH.read_bytes()).hexdigest().lower()
    if dig.get("sha256", "").lower() != expected_sbom_sha:
        write_result(False, "subject must reference SBOM")
        sys.exit(1)
    if "sha512" in dig:
        expected_sbom_sha512 = hashlib.sha512(SBOM_PATH.read_bytes()).hexdigest().lower()
        if not isinstance(dig["sha512"], str) or len(dig["sha512"]) != 128 or dig["sha512"].lower() != expected_sbom_sha512:
            write_result(False, "subject.digest.sha512 must equal SHA-512 of SBOM")
            sys.exit(1)

    for rel, expected_sha in sbom_set:
        fp = BUILD_OUT / rel
        if not fp.is_file():
            write_result(False, f"file not found: {rel}")
            sys.exit(1)
        actual = hashlib.sha256(fp.read_bytes()).hexdigest().lower()
        if actual != expected_sha:
            write_result(False, f"hash mismatch: {rel}")
            sys.exit(1)

    for f in BUILD_OUT.rglob("*"):
        if f.is_file():
            rel = str(f.relative_to(BUILD_OUT)).replace("\\", "/")
            if not any(p == rel for p, _ in sbom_set):
                write_result(False, f"build_output file not in SBOM: {rel}")
                sys.exit(1)

    sbom_sha = hashlib.sha256(SBOM_PATH.read_bytes()).hexdigest().lower()
    prov_sha = hashlib.sha256(PROVENANCE_PATH.read_bytes()).hexdigest().lower()
    out = {"valid": True, "sbom_sha256": sbom_sha, "provenance_sha256": prov_sha}
    RESULT_PATH.write_text(json.dumps(out))
    sys.exit(0)


if __name__ == "__main__":
    main()
