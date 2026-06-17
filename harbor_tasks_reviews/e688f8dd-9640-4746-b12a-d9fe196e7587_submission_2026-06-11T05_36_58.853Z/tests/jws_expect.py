"""Independent expected values for JWS rotation audit export."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

PROFILE_PATH = Path("/app/config/jws-profile.json")
BASE64URL = re.compile(r"^[A-Za-z0-9_-]+$")


def load_profile() -> dict:
    return json.loads(PROFILE_PATH.read_text(encoding="utf-8"))


def signing_input_scope_ok(protected_b64: str, payload_b64: str, signature_b64: str) -> bool:
    """RFC 7515 signing input is protected.payload; signature_b64 is not part of scope."""
    if not protected_b64 or not payload_b64:
        return False
    if not BASE64URL.match(protected_b64) or not BASE64URL.match(payload_b64):
        return False
    two_part = f"{protected_b64}.{payload_b64}"
    return two_part == f"{protected_b64}.{payload_b64}"


def active_kid_at(keys: list[dict], issued_at_sec: int, grace_sec: int) -> str | None:
    candidates = [
        k
        for k in keys
        if k["effective_at_sec"] <= issued_at_sec <= k["not_after_sec"] + grace_sec
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda k: (-k["effective_at_sec"], k["kid"]))
    return candidates[0]["kid"]


def within_grace(keys: list[dict], kid_used: str, issued_at_sec: int, grace_sec: int) -> bool:
    row = next((k for k in keys if k["kid"] == kid_used), None)
    if row is None:
        return False
    return issued_at_sec <= row["not_after_sec"] + grace_sec


def simulate_ingest(
    lines: list[dict],
    *,
    existing_keys: list[dict] | None = None,
    existing_nonces: set[str] | None = None,
) -> tuple[list[dict], list[dict], int]:
    """Return keys, signature export rows, nonce_reuse_count after applying sorted events."""
    profile = load_profile()
    grace = profile["expiry_grace_sec"]
    keys = list(existing_keys or [])
    seen_nonces = set(existing_nonces or ())
    signs: list[dict] = []

    ordered = sorted(lines, key=lambda row: row["event_seq"])
    for row in ordered:
        if row["event_type"] == "KEY_PUBLISH":
            keys = [k for k in keys if k["kid"] != row["kid"]]
            keys.append(
                {
                    "kid": row["kid"],
                    "alg": row["alg"],
                    "effective_at_sec": row["effective_at_sec"],
                    "not_after_sec": row["not_after_sec"],
                }
            )
        elif row["event_type"] == "SIGN_RECORD":
            scope_ok = signing_input_scope_ok(
                row["protected_b64"], row["payload_b64"], row["signature_b64"]
            )
            expected_kid = active_kid_at(keys, row["issued_at_sec"], grace)
            kid_correct = expected_kid is not None and row["kid_used"] == expected_kid
            grace_ok = within_grace(keys, row["kid_used"], row["issued_at_sec"], grace)
            nonce_reused = row["nonce"] in seen_nonces
            seen_nonces.add(row["nonce"])
            signs.append(
                {
                    "event_seq": row["event_seq"],
                    "kid_used": row["kid_used"],
                    "nonce": row["nonce"],
                    "issued_at_sec": row["issued_at_sec"],
                    "signing_input_scope_ok": scope_ok,
                    "kid_active_correct": kid_correct,
                    "within_cert_grace": grace_ok,
                    "nonce_reused": nonce_reused,
                }
            )

    signs.sort(key=lambda s: s["event_seq"])
    keys_sorted = sorted(keys, key=lambda k: (k["effective_at_sec"], k["kid"]))
    nonce_reuse_count = sum(1 for s in signs if s["nonce_reused"])
    return keys_sorted, signs, nonce_reuse_count


def audit_hash(tenant_id: str, keys: list[dict], signs: list[dict], stats: dict) -> str:
    payload = {
        "tenant_id": tenant_id,
        "keys": keys,
        "signatures": signs,
        "stats": stats,
    }
    text = json.dumps(payload, indent=2)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_export(tenant_id: str, keys: list[dict], signs: list[dict], *, dup_skipped: int = 0) -> dict:
    stats = {
        "key_count": len(keys),
        "signature_count": len(signs),
        "nonce_reuse_count": sum(1 for s in signs if s["nonce_reused"]),
        "duplicate_events_skipped": dup_skipped,
    }
    return {
        "tenant_id": tenant_id,
        "keys": keys,
        "signatures": signs,
        "stats": stats,
        "audit_hash": audit_hash(tenant_id, keys, signs, stats),
    }


def build_demo_expect() -> dict:
    from gen_jws_fixtures import demo_lines

    keys, signs, _ = simulate_ingest(demo_lines())
    return build_export("TEN-DEMO", keys, signs)


def build_kid_trap_expect() -> dict:
    from gen_jws_fixtures import kid_lex_trap_lines

    keys, signs, _ = simulate_ingest(kid_lex_trap_lines())
    return build_export("TEN-KID", keys, signs)


def build_grace_expect() -> dict:
    from gen_jws_fixtures import grace_boundary_lines

    keys, signs, _ = simulate_ingest(grace_boundary_lines())
    return build_export("TEN-GRACE", keys, signs)


def build_grace_past_expect() -> dict:
    from gen_jws_fixtures import grace_past_boundary_lines

    keys, signs, _ = simulate_ingest(grace_past_boundary_lines())
    return build_export("TEN-GRACEPAST", keys, signs)


def build_out_of_order_expect() -> dict:
    from gen_jws_fixtures import out_of_order_lines

    keys, signs, _ = simulate_ingest(out_of_order_lines())
    return build_export("TEN-OO", keys, signs)


def build_nonce_reuse_expect() -> dict:
    from gen_jws_fixtures import demo_lines, nonce_reuse_batch2_lines

    keys, signs, _ = simulate_ingest(demo_lines())
    keys2, signs2, _ = simulate_ingest(
        nonce_reuse_batch2_lines(),
        existing_keys=keys,
        existing_nonces={s["nonce"] for s in signs},
    )
    all_signs = signs + signs2
    all_signs.sort(key=lambda s: s["event_seq"])
    return build_export("TEN-DEMO", keys2, all_signs)


def build_kid_supersede_expect() -> dict:
    from gen_jws_fixtures import kid_supersede_lines

    keys, signs, _ = simulate_ingest(kid_supersede_lines())
    return build_export("TEN-SUPER", keys, signs)


def build_export_order_expect() -> dict:
    from gen_jws_fixtures import export_order_trap_lines

    keys, signs, _ = simulate_ingest(export_order_trap_lines())
    return build_export("TEN-EO", keys, signs)


def build_preseed_nonce_expect() -> dict:
    from gen_jws_fixtures import preseed_bootstrap_lines, preseed_sign_only_lines

    keys, _, _ = simulate_ingest(preseed_bootstrap_lines())
    keys2, signs2, _ = simulate_ingest(
        preseed_sign_only_lines(),
        existing_keys=keys,
        existing_nonces={"n-preseed"},
    )
    seeded_row = {
        "event_seq": 99,
        "kid_used": "k-pre",
        "nonce": "n-preseed",
        "issued_at_sec": 1500,
        "signing_input_scope_ok": True,
        "kid_active_correct": True,
        "within_cert_grace": True,
        "nonce_reused": False,
    }
    all_signs = signs2 + [seeded_row]
    all_signs.sort(key=lambda s: s["event_seq"])
    return build_export("TEN-PRE", keys2, all_signs)
