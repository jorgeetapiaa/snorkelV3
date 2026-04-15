import hashlib
import json
import os
import subprocess
import shutil
from datetime import datetime, timedelta
from pathlib import Path

BUILD_OUT = Path("/app/build_output")
DEPLOYED = Path("/app/deployed")
VERIFIER = Path("/app/verifier.py")
DEPLOY_SH = Path("/app/deploy.sh")
RECEIPT_VERIFIER = Path("/app/receipt_verifier.py")
SBOM_PATH = Path("/app/sbom.json")
SBOM_SIG = Path("/app/sbom.json.sig")
PROVENANCE_PATH = Path("/app/provenance.json")
PROVENANCE_SIG = Path("/app/provenance.json.sig")
RESULT_PATH = Path("/app/verification_result.json")
# When provenance has builder_id, receipt must include it (current env has builder_id)
RECEIPT_KEY_ORDER = ["version", "deploy_nonce", "sbom_sha256", "provenance_sha256", "deploy_timestamp_iso8601", "manifest_sha256", "manifest_sha512", "build_output_file_count", "builder_id"]
RECEIPT_METADATA = set(RECEIPT_KEY_ORDER)
RECEIPT_PATH = Path("/app/deploy_receipt")
RECEIPT_SIG = Path("/app/deploy_receipt.sig")
FINGERPRINT_FILE = Path("/app/keys/signing.pub.fingerprint")
CURRENT_TIME_FILE = Path("/app/current_time.txt")
AUDIT_TRAIL_PATH = Path("/app/audit_trail.json")
AUDIT_TRAIL_VERIFIER = Path("/app/audit_trail_verifier.py")


def test_verifier_exists():
    """Agent must produce /app/verifier.py."""
    assert VERIFIER.is_file(), f"Missing {VERIFIER}"


def test_deploy_sh_exists_and_executable():
    """Agent must produce executable /app/deploy.sh."""
    assert DEPLOY_SH.is_file(), f"Missing {DEPLOY_SH}"
    assert os.access(DEPLOY_SH, os.X_OK), f"{DEPLOY_SH} must be executable"


def test_receipt_verifier_exists():
    """Agent must produce /app/receipt_verifier.py."""
    assert RECEIPT_VERIFIER.is_file(), f"Missing {RECEIPT_VERIFIER}"


def test_audit_trail_verifier_exists():
    """Agent must produce /app/audit_trail_verifier.py."""
    assert AUDIT_TRAIL_VERIFIER.is_file(), f"Missing {AUDIT_TRAIL_VERIFIER}"


def test_verifier_passes_on_valid_attestations():
    """Verifier must exit 0 when both SBOM and provenance are valid and consistent."""
    subprocess.run(["python3", str(VERIFIER)], check=True, timeout=15, cwd="/app")
    assert RESULT_PATH.is_file()
    assert json.loads(RESULT_PATH.read_text()).get("valid") is True


def test_verification_result_schema():
    """verification_result.json must contain valid (bool); when valid, sbom_sha256 and provenance_sha256 (64 hex)."""
    assert RESULT_PATH.is_file()
    data = json.loads(RESULT_PATH.read_text())
    assert "valid" in data and isinstance(data["valid"], bool)
    if data.get("valid") is True:
        assert "sbom_sha256" in data and "provenance_sha256" in data
        assert len(data["sbom_sha256"]) == 64 and len(data["provenance_sha256"]) == 64


def test_verification_result_has_non_empty_reason_on_failure():
    """Failure result must include a non-empty reason string."""
    backup = SBOM_SIG.read_bytes()
    try:
        SBOM_SIG.write_bytes(b"invalid")
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        out = json.loads(RESULT_PATH.read_text())
        assert out.get("valid") is False
        assert isinstance(out.get("reason"), str) and out["reason"].strip() != ""
    finally:
        SBOM_SIG.write_bytes(backup)


def test_verifier_fails_when_sbom_signature_invalid():
    """Verifier must exit non-zero when sbom.json.sig is invalid."""
    backup = SBOM_SIG.read_bytes()
    try:
        SBOM_SIG.write_bytes(b"invalid")
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_SIG.write_bytes(backup)


def test_verifier_fails_when_provenance_signature_invalid():
    """Verifier must exit non-zero when provenance.json.sig is invalid."""
    backup = PROVENANCE_SIG.read_bytes()
    try:
        PROVENANCE_SIG.write_bytes(b"invalid")
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_SIG.write_bytes(backup)


def test_verifier_fails_when_wrong_fingerprint():
    """Verifier must exit non-zero when signing.pub.fingerprint does not match the actual key."""
    if not FINGERPRINT_FILE.is_file():
        return
    backup = FINGERPRINT_FILE.read_text()
    try:
        FINGERPRINT_FILE.write_text("0" * 64)
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        FINGERPRINT_FILE.write_text(backup)


def test_verifier_fails_when_fingerprint_file_missing():
    """Verifier must exit non-zero when signing.pub.fingerprint file is missing."""
    if not FINGERPRINT_FILE.is_file():
        return
    backup = FINGERPRINT_FILE.read_text()
    try:
        FINGERPRINT_FILE.unlink()
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        FINGERPRINT_FILE.write_text(backup)


def test_verifier_fails_when_fingerprint_file_invalid_format():
    """Verifier must exit non-zero when fingerprint file is not 64 lowercase hex (e.g. 63 chars or non-hex)."""
    if not FINGERPRINT_FILE.is_file():
        return
    backup = FINGERPRINT_FILE.read_text()
    try:
        FINGERPRINT_FILE.write_text("a" * 63)
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        FINGERPRINT_FILE.write_text(backup)


def test_verifier_fails_when_current_time_outside_window():
    """Verifier must exit non-zero when current_time.txt is outside not_before/not_after."""
    if not CURRENT_TIME_FILE.is_file():
        return
    backup = CURRENT_TIME_FILE.read_text()
    try:
        CURRENT_TIME_FILE.write_text("2025-06-15T10:00:00Z")
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        CURRENT_TIME_FILE.write_text(backup)


def test_verifier_fails_when_current_time_missing():
    """Verifier must exit non-zero when current_time.txt is missing."""
    if not CURRENT_TIME_FILE.is_file():
        return
    backup = CURRENT_TIME_FILE.read_text()
    try:
        CURRENT_TIME_FILE.unlink()
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        CURRENT_TIME_FILE.write_text(backup)


def test_verifier_fails_when_current_time_invalid():
    """Verifier must exit non-zero when current_time.txt is not valid ISO 8601."""
    if not CURRENT_TIME_FILE.is_file():
        return
    backup = CURRENT_TIME_FILE.read_text()
    try:
        CURRENT_TIME_FILE.write_text("not-valid-iso8601")
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        CURRENT_TIME_FILE.write_text(backup)


def test_verifier_fails_when_not_before_after_not_after():
    """Verifier must exit non-zero when provenance not_before > not_after (invalid window)."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        prov["not_before"], prov["not_after"] = prov["not_after"], prov["not_before"]
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_component_extra_key():
    """Verifier must exit non-zero when a component has extra keys (only path and sha256 allowed)."""
    sbom_backup = SBOM_PATH.read_bytes()
    sig_backup = SBOM_SIG.read_bytes()
    try:
        sbom = json.loads(SBOM_PATH.read_text())
        comps = list(sbom.get("components") or [])
        if comps:
            comps[0] = dict(comps[0], **{"comment": "disallowed"})
            sbom["components"] = comps
            SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_material_extra_key():
    """Verifier must exit non-zero when a material entry has extra keys (only path and sha256 allowed)."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        materials = list(prov.get("materials") or [])
        if materials:
            materials[0] = dict(materials[0], **{"comment": "disallowed"})
            prov["materials"] = materials
            PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_components_duplicate_path():
    """Verifier must exit non-zero when SBOM components contain duplicate paths."""
    sbom_backup = SBOM_PATH.read_bytes()
    sbom_sig_backup = SBOM_SIG.read_bytes()
    prov_backup = PROVENANCE_PATH.read_bytes()
    prov_sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        sbom = json.loads(SBOM_PATH.read_text())
        prov = json.loads(PROVENANCE_PATH.read_text())
        comps = list(sbom.get("components") or [])
        materials = list(prov.get("materials") or [])
        if len(comps) < 2 or len(comps) != len(materials):
            return
        # Duplicate first component's path (and matching material) so components have duplicate path
        comps.append({"path": comps[0]["path"], "sha256": comps[0]["sha256"]})
        comps.sort(key=lambda c: c["path"])
        materials.append({"path": materials[0]["path"], "sha256": materials[0]["sha256"]})
        materials.sort(key=lambda m: m["path"])
        sbom["components"] = comps
        prov["materials"] = materials
        SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sbom_sig_backup)
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(prov_sig_backup)


def test_verifier_fails_when_subject_sha256_wrong():
    """Verifier must exit non-zero when subject.digest.sha256 does not match SHA-256 of sbom.json."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        prov.setdefault("subject", {}).setdefault("digest", {})["sha256"] = "0" * 64
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_subject_digest_extra_key():
    """Verifier must exit non-zero when subject.digest has keys other than sha256 and sha512."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        prov.setdefault("subject", {}).setdefault("digest", {})["extra"] = "disallowed"
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_component_empty_path():
    """Verifier must exit non-zero when a component has empty or whitespace-only path."""
    sbom_backup = SBOM_PATH.read_bytes()
    sig_backup = SBOM_SIG.read_bytes()
    try:
        sbom = json.loads(SBOM_PATH.read_text())
        comps = list(sbom.get("components") or [])
        if comps:
            comps[0] = {"path": "", "sha256": comps[0].get("sha256", "0" * 64)}
            sbom["components"] = comps
            SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_components_not_sorted():
    """Verifier must exit non-zero when SBOM components are not sorted by path."""
    sbom_backup = SBOM_PATH.read_bytes()
    sig_backup = SBOM_SIG.read_bytes()
    try:
        with open(SBOM_PATH) as f:
            sbom = json.load(f)
        comps = sbom.get("components", [])
        if len(comps) >= 2:
            comps[0], comps[1] = comps[1], comps[0]
            sbom["components"] = comps
            SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_materials_not_array():
    """Verifier must exit non-zero when provenance materials is not an array."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        prov["materials"] = {}
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_material_entry_missing_fields():
    """Verifier must exit non-zero when a material entry is missing path or sha256."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        materials = list(prov.get("materials") or [])
        if materials:
            materials[0] = {"path": materials[0].get("path", "x")}
            prov["materials"] = materials
            PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_path_not_normalized():
    """Verifier must exit non-zero when a path in provenance is not normalized (e.g. leading ./)."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        with open(PROVENANCE_PATH) as f:
            prov = json.load(f)
        materials = prov.get("materials") or []
        if materials:
            materials[0]["path"] = "./" + materials[0]["path"].lstrip("./")
            prov["materials"] = materials
            PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_path_contains_dotdot():
    """Verifier must reject path values containing '..'."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        materials = prov.get("materials") or []
        if materials:
            materials[0]["path"] = "../" + materials[0]["path"].lstrip("./")
            prov["materials"] = materials
            PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_path_has_leading_slash():
    """Verifier must reject path values beginning with '/'."""
    sbom_backup = SBOM_PATH.read_bytes()
    sbom_sig_backup = SBOM_SIG.read_bytes()
    prov_backup = PROVENANCE_PATH.read_bytes()
    prov_sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        sbom = json.loads(SBOM_PATH.read_text())
        prov = json.loads(PROVENANCE_PATH.read_text())
        comps = list(sbom.get("components") or [])
        mats = list(prov.get("materials") or [])
        if comps and mats:
            bad_path = "/" + comps[0]["path"].lstrip("/")
            comps[0]["path"] = bad_path
            mats[0]["path"] = bad_path
            sbom["components"] = comps
            prov["materials"] = mats
            SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
            PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sbom_sig_backup)
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(prov_sig_backup)


def test_verifier_fails_when_path_has_double_slash_or_dot_segment():
    """Verifier must reject path values containing '//' or '/./'."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        materials = prov.get("materials") or []
        if not materials:
            return
        for bad in ("assets//logo.png", "scripts/./init.sh"):
            materials[0]["path"] = bad
            prov["materials"] = materials
            PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_sbom_extra_key():
    """Verifier must exit non-zero when SBOM has an extra top-level key."""
    sbom_backup = SBOM_PATH.read_bytes()
    sig_backup = SBOM_SIG.read_bytes()
    try:
        sbom = json.loads(SBOM_PATH.read_text())
        sbom["extra"] = "not_allowed"
        SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_provenance_extra_key():
    """Verifier must exit non-zero when provenance has an extra top-level key."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        prov["extra"] = "not_allowed"
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_sbom_provenance_inconsistent():
    """Verifier must exit non-zero when SBOM and provenance materials differ."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        with open(PROVENANCE_PATH) as f:
            prov = json.load(f)
        if prov.get("materials"):
            prov["materials"][0]["sha256"] = "0" * 64
        with open(PROVENANCE_PATH, "w") as f:
            json.dump(prov, f, indent=2, sort_keys=True)
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_materials_wrong_order():
    """Verifier must exit non-zero when provenance materials are not in same order as SBOM components."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        with open(PROVENANCE_PATH) as f:
            prov = json.load(f)
        mats = prov.get("materials") or []
        if len(mats) >= 2:
            mats[0], mats[1] = mats[1], mats[0]
            prov["materials"] = mats
            with open(PROVENANCE_PATH, "w") as f:
                json.dump(prov, f, indent=2, sort_keys=True)
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_path_trailing_slash():
    """Verifier must exit non-zero when a component path ends with trailing slash."""
    sbom_backup = SBOM_PATH.read_bytes()
    sig_backup = SBOM_SIG.read_bytes()
    try:
        sbom = json.loads(SBOM_PATH.read_text())
        comps = sbom.get("components") or []
        if not comps:
            return
        comps[0] = dict(comps[0], path=comps[0]["path"] + "/")
        sbom["components"] = comps
        SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_subject_sha512_wrong():
    """Verifier must exit non-zero when subject.digest.sha512 is present but does not match SHA-512 of SBOM."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        if not (prov.get("subject") and isinstance(prov["subject"].get("digest"), dict)):
            return
        prov["subject"]["digest"]["sha512"] = "0" * 128
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_subject_digest_missing_sha256():
    """Verifier must exit non-zero when provenance subject.digest does not contain sha256."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        if prov.get("subject") and isinstance(prov["subject"].get("digest"), dict):
            prov["subject"]["digest"] = {}
            PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
            subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
                check=True, timeout=5, cwd="/app",
            )
            r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
            assert r.returncode != 0
            assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_deploy_populates_deployed_and_receipt():
    """Deploy must copy build_output to deployed and create deploy_receipt with sbom_sha256 and provenance_sha256."""
    if DEPLOYED.exists():
        shutil.rmtree(DEPLOYED)
    subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    assert DEPLOYED.is_dir()
    for p in BUILD_OUT.rglob("*"):
        if p.is_file():
            rel = p.relative_to(BUILD_OUT)
            dp = DEPLOYED / rel
            assert dp.is_file(), f"deployed must contain {rel}"
            assert p.read_bytes() == dp.read_bytes()
    assert RECEIPT_PATH.is_file()
    assert RECEIPT_SIG.is_file()
    receipt = json.loads(RECEIPT_PATH.read_text())
    assert receipt.get("version") == 1
    assert "deploy_nonce" in receipt and len(receipt["deploy_nonce"]) == 64
    assert all(c in "0123456789abcdef" for c in receipt["deploy_nonce"].lower())
    assert receipt["deploy_nonce"].lower() != "0" * 64, "deploy_nonce must not be all zeros"
    assert "sbom_sha256" in receipt and len(receipt["sbom_sha256"]) == 64
    assert "provenance_sha256" in receipt and len(receipt["provenance_sha256"]) == 64
    assert "deploy_timestamp_iso8601" in receipt and isinstance(receipt["deploy_timestamp_iso8601"], str)
    assert "manifest_sha256" in receipt and len(receipt["manifest_sha256"]) == 64
    assert "manifest_sha512" in receipt and len(receipt["manifest_sha512"]) == 128
    metadata_keys = RECEIPT_METADATA
    path_keys = sorted(k for k in receipt if k not in metadata_keys)
    assert "build_output_file_count" in receipt and receipt["build_output_file_count"] == len(path_keys)
    deployed_paths = {str(p.relative_to(DEPLOYED)).replace("\\", "/") for p in DEPLOYED.rglob("*") if p.is_file()}
    assert set(receipt.keys()) == metadata_keys | deployed_paths, "receipt must have no extra or missing top-level keys"
    expected_order = RECEIPT_KEY_ORDER + path_keys
    assert list(receipt.keys()) == expected_order, "receipt keys must be in exact order"
    canonical = "".join(p + "\0" + receipt[p] + "\n" for p in path_keys).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest().lower() == receipt["manifest_sha256"].lower()
    assert hashlib.sha512(canonical).hexdigest().lower() == receipt["manifest_sha512"].lower()
    assert hashlib.sha256(SBOM_PATH.read_bytes()).hexdigest().lower() == receipt["sbom_sha256"].lower()
    assert hashlib.sha256(PROVENANCE_PATH.read_bytes()).hexdigest().lower() == receipt["provenance_sha256"].lower()
    vr = json.loads(RESULT_PATH.read_text())
    assert vr.get("valid") is True and "sbom_sha256" in vr and "provenance_sha256" in vr
    assert vr["sbom_sha256"].lower() == receipt["sbom_sha256"].lower()
    assert vr["provenance_sha256"].lower() == receipt["provenance_sha256"].lower()
    if "builder_id" in json.loads(PROVENANCE_PATH.read_text()):
        assert "builder_id" in receipt and receipt["builder_id"] == json.loads(PROVENANCE_PATH.read_text())["builder_id"]
    assert AUDIT_TRAIL_PATH.is_file(), "deploy must produce audit_trail.json"
    audit = json.loads(AUDIT_TRAIL_PATH.read_text())
    assert set(audit.keys()) == {"steps", "deploy_timestamp_iso8601"}, "audit_trail must have steps and deploy_timestamp_iso8601"
    for step in audit.get("steps", []):
        assert "timestamp_iso8601" in step, "each audit step must have timestamp_iso8601"
    assert audit.get("deploy_timestamp_iso8601") == receipt.get("deploy_timestamp_iso8601")
    assert len(audit["steps"]) == 3
    s0, s1, s2 = audit["steps"][0], audit["steps"][1], audit["steps"][2]
    assert s0.get("step") == "verifier" and s0.get("success") is True
    assert "verification_result_sha256" in s0 and len(s0["verification_result_sha256"]) == 64
    assert hashlib.sha256(RESULT_PATH.read_bytes()).hexdigest().lower() == s0["verification_result_sha256"].lower()
    assert s1.get("step") == "deploy" and s1.get("success") is True
    assert "receipt_sha256" in s1 and "previous_step_sha256" in s1
    assert s1["previous_step_sha256"].lower() == s0["verification_result_sha256"].lower()
    assert hashlib.sha256(RECEIPT_PATH.read_bytes()).hexdigest().lower() == s1["receipt_sha256"].lower()
    assert s2.get("step") == "receipt_verifier" and s2.get("success") is True
    assert s2.get("previous_step_sha256").lower() == s1["receipt_sha256"].lower()


def test_audit_trail_verifier_passes():
    """Audit trail verifier must exit 0 when audit_trail.json is valid."""
    if not AUDIT_TRAIL_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], check=True, timeout=5, cwd="/app")


def test_audit_trail_verifier_fails_when_invalid():
    """Audit trail verifier must exit non-zero when steps are wrong or success is false."""
    if not AUDIT_TRAIL_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        AUDIT_TRAIL_PATH.write_text(json.dumps({"steps": [{"step": "verifier", "success": False}]}))
        r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
        assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_extra_key():
    """Audit trail verifier must exit non-zero when audit_trail has an extra top-level key."""
    if not AUDIT_TRAIL_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        trail["extra"] = "forbidden"
        AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
        r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
        assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_receipt_sha256_missing():
    """Audit trail verifier must exit non-zero when deploy step lacks receipt_sha256."""
    if not AUDIT_TRAIL_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        for s in trail["steps"]:
            if s.get("step") == "deploy":
                s.pop("receipt_sha256", None)
                break
        AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
        r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
        assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_receipt_sha256_mismatch():
    """Audit trail verifier must exit non-zero when deploy step receipt_sha256 does not match deploy_receipt file."""
    if not AUDIT_TRAIL_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        for s in trail["steps"]:
            if s.get("step") == "deploy":
                s["receipt_sha256"] = "0" * 64
                break
        AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
        r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
        assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_chain_broken():
    """Audit trail verifier must exit non-zero when previous_step_sha256 chain is wrong."""
    if not AUDIT_TRAIL_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        for s in trail["steps"]:
            if s.get("step") == "deploy":
                s["previous_step_sha256"] = "0" * 64
                break
        AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
        r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
        assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_deploy_timestamp_missing():
    """Audit trail verifier must exit non-zero when deploy_timestamp_iso8601 is missing."""
    if not AUDIT_TRAIL_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        trail.pop("deploy_timestamp_iso8601", None)
        AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
        r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
        assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_deploy_timestamp_mismatch():
    """Audit trail verifier must exit non-zero when deploy_timestamp_iso8601 does not match receipt."""
    if not AUDIT_TRAIL_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        trail["deploy_timestamp_iso8601"] = "2020-01-01T00:00:00Z"
        AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
        r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
        assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_step_timestamp_missing():
    """Audit trail verifier must exit non-zero when a step is missing timestamp_iso8601."""
    if not AUDIT_TRAIL_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        if trail.get("steps") and len(trail["steps"]) > 0:
            trail["steps"][0].pop("timestamp_iso8601", None)
            AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
            r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
            assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_step_timestamps_not_non_decreasing():
    """Audit trail verifier must exit non-zero when step timestamps are not non-decreasing."""
    if not AUDIT_TRAIL_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = AUDIT_TRAIL_PATH.read_bytes()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        steps = trail.get("steps") or []
        if len(steps) >= 3 and all(s.get("timestamp_iso8601") for s in steps):
            steps[0]["timestamp_iso8601"] = "2025-06-15T12:00:00Z"
            steps[1]["timestamp_iso8601"] = "2025-06-15T11:00:00Z"
            steps[2]["timestamp_iso8601"] = "2025-06-15T12:00:00Z"
            AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
            r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
            assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup)


def test_audit_trail_verifier_fails_when_step_timestamp_outside_24h():
    """Audit trail verifier must exit non-zero when a step timestamp is outside 24h before current time."""
    if not AUDIT_TRAIL_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    if not CURRENT_TIME_FILE.is_file():
        return
    backup_trail = AUDIT_TRAIL_PATH.read_bytes()
    backup_time = CURRENT_TIME_FILE.read_text()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        steps = trail.get("steps") or []
        if len(steps) > 0 and steps[0].get("timestamp_iso8601"):
            steps[0]["timestamp_iso8601"] = "2020-01-01T00:00:00Z"
            AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
            r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
            assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup_trail)
        CURRENT_TIME_FILE.write_text(backup_time)


def test_audit_trail_verifier_fails_when_step_timestamp_in_future():
    """Audit trail verifier must exit non-zero when a step timestamp is in the future vs current_time.txt."""
    if not AUDIT_TRAIL_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    if not CURRENT_TIME_FILE.is_file():
        return
    backup_trail = AUDIT_TRAIL_PATH.read_bytes()
    backup_time = CURRENT_TIME_FILE.read_text()
    try:
        trail = json.loads(AUDIT_TRAIL_PATH.read_text())
        steps = trail.get("steps") or []
        if len(steps) > 0:
            CURRENT_TIME_FILE.write_text("2025-06-15T10:00:00Z")
            steps[0]["timestamp_iso8601"] = "2025-06-16T10:00:01Z"
            AUDIT_TRAIL_PATH.write_text(json.dumps(trail, indent=2))
            r = subprocess.run(["python3", str(AUDIT_TRAIL_VERIFIER)], timeout=5, cwd="/app")
            assert r.returncode != 0
    finally:
        AUDIT_TRAIL_PATH.write_bytes(backup_trail)
        CURRENT_TIME_FILE.write_text(backup_time)


def test_receipt_verifier_fails_when_receipt_has_builder_id_but_provenance_does_not():
    """Receipt verifier must exit non-zero when receipt contains builder_id but provenance does not."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    prov_sig_backup = PROVENANCE_SIG.read_bytes()
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    prov = json.loads(PROVENANCE_PATH.read_text())
    if "builder_id" not in prov:
        return  # test only when we can create the scenario
    try:
        prov.pop("builder_id")
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["builder_id"] = "extra-builder"
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(prov_sig_backup)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")


def test_receipt_verifier_fails_when_builder_id_mismatch():
    """Receipt verifier must exit non-zero when provenance has builder_id but receipt builder_id does not match."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    if "builder_id" not in json.loads(PROVENANCE_PATH.read_text()):
        return
    backup = RECEIPT_PATH.read_bytes()
    backup_sig = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["builder_id"] = "wrong-builder"
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup)
        RECEIPT_SIG.write_bytes(backup_sig)


def test_receipt_verifier_passes_on_valid_receipt():
    """Receipt verifier must exit 0 when receipt and attestations are valid."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    subprocess.run(["python3", str(RECEIPT_VERIFIER)], check=True, timeout=10, cwd="/app")


def test_receipt_verifier_fails_when_receipt_too_old():
    """Receipt verifier must exit non-zero when deploy_timestamp is more than 24h before current time (replay protection)."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    if not CURRENT_TIME_FILE.is_file():
        return
    receipt = json.loads(RECEIPT_PATH.read_text())
    ts = receipt.get("deploy_timestamp_iso8601")
    if not ts:
        return
    deploy_dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    current_dt = deploy_dt + timedelta(hours=25)
    current_str = current_dt.strftime("%Y-%m-%dT%H:%M:%S") + "Z"
    backup_time = CURRENT_TIME_FILE.read_text()
    try:
        CURRENT_TIME_FILE.write_text(current_str)
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0, "receipt_verifier must reject receipt older than 24h (replay protection)"
    finally:
        CURRENT_TIME_FILE.write_text(backup_time)


def _resign_receipt():
    """Re-sign deploy_receipt with the task key."""
    subprocess.run(
        ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(RECEIPT_SIG), str(RECEIPT_PATH)],
        check=True, timeout=5, cwd="/app",
    )


def test_receipt_verifier_fails_when_version_not_one():
    """Receipt verifier must reject receipts with version != 1."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["version"] = 2
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_manifest_sha256_mismatch():
    """Receipt verifier must exit non-zero when manifest_sha256 does not match computed manifest hash."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["manifest_sha256"] = "0" * 64
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_manifest_sha256_missing():
    """Receipt verifier must exit non-zero when manifest_sha256 is absent."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt.pop("manifest_sha256", None)
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_manifest_sha512_mismatch():
    """Receipt verifier must exit non-zero when manifest_sha512 does not match computed."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["manifest_sha512"] = "0" * 128
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_build_output_file_count_wrong():
    """Receipt verifier must exit non-zero when build_output_file_count does not equal path count."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["build_output_file_count"] = 999
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_deploy_nonce_missing():
    """Receipt verifier must exit non-zero when deploy_nonce is absent."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt.pop("deploy_nonce", None)
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_deploy_nonce_all_zeros():
    """Receipt verifier must exit non-zero when deploy_nonce is all zeros."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["deploy_nonce"] = "0" * 64
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_deploy_nonce_invalid():
    """Receipt verifier must exit non-zero when deploy_nonce is not 64 lowercase hex."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["deploy_nonce"] = "G" * 64
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_verification_result_mismatch():
    """Receipt verifier must exit non-zero when receipt sbom_sha256/provenance_sha256 do not match verification_result.json."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = RESULT_PATH.read_bytes()
    try:
        result = json.loads(RESULT_PATH.read_text())
        result["sbom_sha256"] = "0" * 64
        RESULT_PATH.write_text(json.dumps(result, indent=2, sort_keys=False))
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RESULT_PATH.write_bytes(backup)


def test_receipt_verifier_fails_when_receipt_key_order_wrong():
    """Receipt verifier must exit non-zero when receipt keys are not in exact order (version, deploy_nonce, ...)."""
    if DEPLOYED.exists():
        shutil.rmtree(DEPLOYED)
    subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        from collections import OrderedDict
        wrong_order = OrderedDict([
            ("version", receipt["version"]),
            ("deploy_timestamp_iso8601", receipt["deploy_timestamp_iso8601"]),
            ("deploy_nonce", receipt["deploy_nonce"]),
            ("sbom_sha256", receipt["sbom_sha256"]),
            ("provenance_sha256", receipt["provenance_sha256"]),
            ("manifest_sha256", receipt["manifest_sha256"]),
            ("manifest_sha512", receipt["manifest_sha512"]),
            ("build_output_file_count", receipt["build_output_file_count"]),
        ])
        if "builder_id" in receipt:
            wrong_order["builder_id"] = receipt["builder_id"]
        for k in sorted(k for k in receipt if k not in RECEIPT_KEY_ORDER):
            wrong_order[k] = receipt[k]
        RECEIPT_PATH.write_text(json.dumps(wrong_order, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_extra_top_level_key():
    """Receipt verifier must exit non-zero when receipt has an extra top-level key."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["extra_key"] = "forbidden"
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_path_keys_not_lexicographic():
    """Receipt verifier must exit non-zero when path keys in receipt are not in lexicographic order."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    receipt = json.loads(RECEIPT_PATH.read_text())
    path_keys = [k for k in receipt if k not in RECEIPT_METADATA]
    if len(path_keys) < 2:
        return
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        reordered = {k: receipt[k] for k in receipt if k in RECEIPT_METADATA}
        reordered.update((k, receipt[k]) for k in reversed(path_keys))
        RECEIPT_PATH.write_text(json.dumps(reordered, indent=2))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_verification_result_missing_or_invalid():
    """Receipt verifier must exit non-zero when verification_result.json is missing or has valid not true."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup = RESULT_PATH.read_bytes()
    try:
        RESULT_PATH.write_text(json.dumps({"valid": False}))
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RESULT_PATH.write_bytes(backup)


def test_receipt_verifier_fails_when_deploy_timestamp_empty():
    """Receipt verifier must exit non-zero when deploy_timestamp_iso8601 is empty string."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["deploy_timestamp_iso8601"] = ""
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_sbom_sha256_wrong_length():
    """Receipt verifier must exit non-zero when sbom_sha256 in receipt is not exactly 64 hex characters."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt = json.loads(RECEIPT_PATH.read_text())
        receipt["sbom_sha256"] = "a" * 63
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_receipt_signature_invalid():
    """Receipt verifier must exit non-zero when deploy_receipt.sig is invalid."""
    if not RECEIPT_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    sig_backup = RECEIPT_SIG.read_bytes()
    try:
        RECEIPT_SIG.write_bytes(b"invalid_signature")
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_SIG.write_bytes(sig_backup)


def test_receipt_verifier_fails_when_sbom_signature_invalid():
    """Receipt verifier must exit non-zero when sbom.json.sig is invalid (must verify both attestation signatures)."""
    if not RECEIPT_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    sig_backup = SBOM_SIG.read_bytes()
    try:
        SBOM_SIG.write_bytes(b"invalid_signature")
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        SBOM_SIG.write_bytes(sig_backup)


def test_receipt_verifier_fails_when_provenance_signature_invalid():
    """Receipt verifier must exit non-zero when provenance.json.sig is invalid."""
    if not RECEIPT_PATH.is_file():
        if DEPLOYED.exists():
            shutil.rmtree(DEPLOYED)
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        PROVENANCE_SIG.write_bytes(b"invalid_signature")
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_receipt_verifier_fails_when_path_value_uppercase_hex():
    """Receipt verifier must exit non-zero when a receipt path value is not strictly 64 lowercase hex (reject uppercase)."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    receipt = json.loads(RECEIPT_PATH.read_text())
    path_keys = [k for k in receipt if k not in RECEIPT_METADATA]
    if not path_keys:
        return
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        first_path = path_keys[0]
        orig_val = receipt[first_path]
        receipt[first_path] = orig_val.upper()
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_fingerprint_file_missing():
    """Receipt verifier must exit non-zero when signing.pub.fingerprint file is missing."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    if not FINGERPRINT_FILE.is_file():
        return
    backup = FINGERPRINT_FILE.read_text()
    try:
        FINGERPRINT_FILE.unlink()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        FINGERPRINT_FILE.write_text(backup)


def test_receipt_verifier_fails_when_fingerprint_file_invalid_format():
    """Receipt verifier must exit non-zero when fingerprint file is not 64 lowercase hex."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    if not FINGERPRINT_FILE.is_file():
        return
    backup = FINGERPRINT_FILE.read_text()
    try:
        FINGERPRINT_FILE.write_text("a" * 63)
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        FINGERPRINT_FILE.write_text(backup)


def test_deploy_fails_when_verifier_fails():
    """When verifier fails, deploy must exit non-zero and not copy."""
    backup = SBOM_SIG.read_bytes()
    if DEPLOYED.exists():
        shutil.rmtree(DEPLOYED)
    RECEIPT_PATH.unlink(missing_ok=True)
    RECEIPT_SIG.unlink(missing_ok=True)
    try:
        SBOM_SIG.write_bytes(b"invalid")
        r = subprocess.run(["bash", str(DEPLOY_SH)], cwd="/app", timeout=15)
        assert r.returncode != 0
        assert not DEPLOYED.exists() or not any(DEPLOYED.iterdir())
        assert not RECEIPT_PATH.is_file()
        assert not RECEIPT_SIG.is_file()
    finally:
        SBOM_SIG.write_bytes(backup)


def test_deploy_fails_when_receipt_verifier_fails():
    """When receipt_verifier fails, deploy must exit non-zero (deploy runs receipt_verifier after writing receipt)."""
    receipt_verifier_path = Path("/app/receipt_verifier.py")
    backup = receipt_verifier_path.read_text()
    try:
        receipt_verifier_path.write_text("#!/usr/bin/env python3\nimport sys\nsys.exit(1)\n")
        r = subprocess.run(["bash", str(DEPLOY_SH)], cwd="/app", timeout=25)
        assert r.returncode != 0
    finally:
        receipt_verifier_path.write_text(backup)


def test_deploy_fails_when_audit_trail_verifier_fails():
    """When audit_trail_verifier fails, deploy must exit non-zero (deploy runs audit_trail_verifier after writing trail)."""
    audit_verifier_path = Path("/app/audit_trail_verifier.py")
    backup = audit_verifier_path.read_text()
    try:
        audit_verifier_path.write_text("#!/usr/bin/env python3\nimport sys\nsys.exit(1)\n")
        r = subprocess.run(["bash", str(DEPLOY_SH)], cwd="/app", timeout=25)
        assert r.returncode != 0
    finally:
        audit_verifier_path.write_text(backup)


def test_verifier_fails_when_build_output_hash_mismatch():
    """Verifier must exit non-zero when a build_output file's content no longer matches SBOM/provenance digests."""
    # Ensure we start from a valid state.
    subprocess.run(["python3", str(VERIFIER)], check=True, timeout=15, cwd="/app")
    # Pick a real file under build_output and tamper its bytes.
    target = next((p for p in BUILD_OUT.rglob("*") if p.is_file()), None)
    assert target is not None, "expected at least one file under build_output"
    backup = target.read_bytes()
    try:
        target.write_bytes(backup + b"tamper")
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        target.write_bytes(backup)


def test_verifier_fails_when_build_output_has_extra_file():
    """Verifier must exit non-zero when build_output contains a regular file not listed in SBOM components."""
    subprocess.run(["python3", str(VERIFIER)], check=True, timeout=15, cwd="/app")
    extra = BUILD_OUT / "_tb_extra_probe.txt"
    try:
        extra.write_bytes(b"unlisted")
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        extra.unlink(missing_ok=True)


def test_receipt_verifier_fails_when_deployed_hash_mismatch():
    """Receipt verifier must exit non-zero when a deployed file's content no longer matches the receipt hash."""
    # Ensure we have a fresh successful deploy and receipt.
    if DEPLOYED.exists():
        shutil.rmtree(DEPLOYED)
    subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    assert RECEIPT_PATH.is_file()
    assert DEPLOYED.is_dir()
    target = next((p for p in DEPLOYED.rglob("*") if p.is_file()), None)
    assert target is not None, "expected at least one file under deployed"
    backup = target.read_bytes()
    try:
        target.write_bytes(backup + b"tamper")
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        target.write_bytes(backup)


def test_verifier_fails_when_build_output_contains_symlink():
    """Verifier must exit non-zero if the build_output tree contains a symlink."""
    subprocess.run(["python3", str(VERIFIER)], check=True, timeout=15, cwd="/app")
    link = BUILD_OUT / "_tb_symlink_probe"
    try:
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to("/etc/hosts")
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        if link.is_symlink() or link.exists():
            link.unlink()


def test_receipt_verifier_fails_when_deployed_contains_symlink():
    """Receipt verifier must exit non-zero if the deployed tree contains a symlink."""
    if DEPLOYED.exists():
        shutil.rmtree(DEPLOYED)
    subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    link = DEPLOYED / "_tb_symlink_probe"
    try:
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to("/etc/hosts")
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
    finally:
        if link.is_symlink() or link.exists():
            link.unlink()


def test_verifier_fails_when_sbom_version_not_one():
    """Verifier must exit non-zero when SBOM version is not 1."""
    sbom_backup = SBOM_PATH.read_bytes()
    sig_backup = SBOM_SIG.read_bytes()
    try:
        sbom = json.loads(SBOM_PATH.read_text())
        sbom["version"] = 2
        SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_provenance_version_not_one():
    """Verifier must exit non-zero when provenance version is not 1."""
    prov_backup = PROVENANCE_PATH.read_bytes()
    sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        prov = json.loads(PROVENANCE_PATH.read_text())
        prov["version"] = 2
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(sig_backup)


def test_verifier_fails_when_component_hash_wrong_length():
    """Verifier must exit non-zero when a component or material sha256 is not exactly 64 characters."""
    sbom_backup = SBOM_PATH.read_bytes()
    sbom_sig_backup = SBOM_SIG.read_bytes()
    prov_backup = PROVENANCE_PATH.read_bytes()
    prov_sig_backup = PROVENANCE_SIG.read_bytes()
    try:
        sbom = json.loads(SBOM_PATH.read_text())
        prov = json.loads(PROVENANCE_PATH.read_text())
        comps = list(sbom.get("components") or [])
        materials = list(prov.get("materials") or [])
        if not comps or len(comps) != len(materials):
            return
        bad_hash = "a" * 63
        comps[0] = {"path": comps[0]["path"], "sha256": bad_hash}
        materials[0] = {"path": materials[0]["path"], "sha256": bad_hash}
        sbom["components"] = comps
        prov["materials"] = materials
        SBOM_PATH.write_text(json.dumps(sbom, indent=2, sort_keys=True))
        PROVENANCE_PATH.write_text(json.dumps(prov, indent=2, sort_keys=True))
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(SBOM_SIG), str(SBOM_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", "/app/keys/signing.key", "-out", str(PROVENANCE_SIG), str(PROVENANCE_PATH)],
            check=True, timeout=5, cwd="/app",
        )
        r = subprocess.run(["python3", str(VERIFIER)], timeout=15, cwd="/app")
        assert r.returncode != 0
        assert json.loads(RESULT_PATH.read_text()).get("valid") is False
    finally:
        SBOM_PATH.write_bytes(sbom_backup)
        SBOM_SIG.write_bytes(sbom_sig_backup)
        PROVENANCE_PATH.write_bytes(prov_backup)
        PROVENANCE_SIG.write_bytes(prov_sig_backup)


def test_receipt_verifier_fails_when_receipt_paths_extra_key():
    """Receipt verifier must exit non-zero when receipt has a path key that does not exist under deployed."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    receipt = json.loads(RECEIPT_PATH.read_text())
    path_keys = [k for k in receipt if k not in RECEIPT_METADATA]
    extra_path = "nonexistent_extra_file.txt"
    if extra_path in path_keys:
        return
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        receipt[extra_path] = "0" * 64
        new_path_keys = sorted(path_keys + [extra_path])
        reordered = {k: receipt[k] for k in RECEIPT_KEY_ORDER if k in receipt}
        reordered.update((k, receipt[k]) for k in new_path_keys)
        RECEIPT_PATH.write_text(json.dumps(reordered, indent=2))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)


def test_receipt_verifier_fails_when_path_value_not_64_chars():
    """Receipt verifier must exit non-zero when a receipt path value is not exactly 64 characters (e.g. 63 or 65)."""
    if not RECEIPT_PATH.is_file():
        subprocess.run(["bash", str(DEPLOY_SH)], check=True, timeout=25, cwd="/app")
    receipt = json.loads(RECEIPT_PATH.read_text())
    path_keys = [k for k in receipt if k not in RECEIPT_METADATA]
    if not path_keys:
        return
    backup_r = RECEIPT_PATH.read_bytes()
    backup_s = RECEIPT_SIG.read_bytes()
    try:
        first_path = path_keys[0]
        orig_val = receipt[first_path]
        receipt[first_path] = orig_val[:63]
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=False))
        _resign_receipt()
        r = subprocess.run(["python3", str(RECEIPT_VERIFIER)], timeout=10, cwd="/app")
        assert r.returncode != 0
    finally:
        RECEIPT_PATH.write_bytes(backup_r)
        RECEIPT_SIG.write_bytes(backup_s)
