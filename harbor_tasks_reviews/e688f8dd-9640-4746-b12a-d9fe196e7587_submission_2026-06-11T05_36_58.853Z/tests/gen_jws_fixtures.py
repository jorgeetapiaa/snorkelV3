"""Generate JSONL JWS rotation fixtures with canonical line_crc for verifier tests."""

from __future__ import annotations

import json
from pathlib import Path


def canonical_bytes(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def crc16_ccitt(data: bytes) -> str:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{crc:04x}"


def stamp(obj: dict, *, include_crc: bool = True) -> dict:
    out = dict(obj)
    out.pop("line_crc", None)
    if include_crc:
        out["line_crc"] = crc16_ccitt(canonical_bytes(out))
    return out


def write_jsonl(path: Path, lines: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(json.dumps(line, sort_keys=True, separators=(",", ":")) for line in lines)
    path.write_text(text + "\n", encoding="utf-8")


def demo_lines() -> list[dict]:
    """Public TEN-DEMO: two keys and two valid signatures."""
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-DEMO-1",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k-old",
                "not_after_sec": 4000,
                "tenant_id": "TEN-DEMO",
            }
        ),
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-DEMO-1",
                "effective_at_sec": 3000,
                "event_seq": 2,
                "event_type": "KEY_PUBLISH",
                "kid": "k-new",
                "not_after_sec": 9000,
                "tenant_id": "TEN-DEMO",
            }
        ),
        stamp(
            {
                "batch_id": "BATCH-DEMO-1",
                "event_seq": 3,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 3500,
                "kid_used": "k-new",
                "nonce": "n-demo-1",
                "payload_b64": "cGF5bG9hZA",
                "protected_b64": "aGVhZGVy",
                "signature_b64": "c2ln",
                "tenant_id": "TEN-DEMO",
            }
        ),
        stamp(
            {
                "batch_id": "BATCH-DEMO-1",
                "event_seq": 4,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 4100,
                "kid_used": "k-new",
                "nonce": "n-demo-2",
                "payload_b64": "cGF5bG9hZDI",
                "protected_b64": "aGVhZGVyMg",
                "signature_b64": "c2lnMg",
                "tenant_id": "TEN-DEMO",
            }
        ),
    ]


def kid_lex_trap_lines() -> list[dict]:
    """k-z effective before k-a but lex order favors broken kid picker."""
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-KID-1",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k-z",
                "not_after_sec": 8000,
                "tenant_id": "TEN-KID",
            }
        ),
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-KID-1",
                "effective_at_sec": 2000,
                "event_seq": 2,
                "event_type": "KEY_PUBLISH",
                "kid": "k-a",
                "not_after_sec": 8000,
                "tenant_id": "TEN-KID",
            }
        ),
        stamp(
            {
                "batch_id": "BATCH-KID-1",
                "event_seq": 3,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 2500,
                "kid_used": "k-a",
                "nonce": "n-kid-1",
                "payload_b64": "cGF5",
                "protected_b64": "aGVh",
                "signature_b64": "c2ln",
                "tenant_id": "TEN-KID",
            }
        ),
    ]


def grace_past_boundary_lines() -> list[dict]:
    """issued_at_sec strictly past not_after_sec + expiry_grace_sec (300)."""
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-GRACEPAST-1",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k-grace-past",
                "not_after_sec": 5000,
                "tenant_id": "TEN-GRACEPAST",
            }
        ),
        stamp(
            {
                "batch_id": "BATCH-GRACEPAST-1",
                "event_seq": 2,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 5301,
                "kid_used": "k-grace-past",
                "nonce": "n-grace-past-1",
                "payload_b64": "cGF5",
                "protected_b64": "aGVh",
                "signature_b64": "c2ln",
                "tenant_id": "TEN-GRACEPAST",
            }
        ),
    ]


def grace_boundary_lines() -> list[dict]:
    """issued_at_sec inside expiry_grace_sec after not_after_sec."""
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-GRACE-1",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k-grace",
                "not_after_sec": 5000,
                "tenant_id": "TEN-GRACE",
            }
        ),
        stamp(
            {
                "batch_id": "BATCH-GRACE-1",
                "event_seq": 2,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 5100,
                "kid_used": "k-grace",
                "nonce": "n-grace-1",
                "payload_b64": "cGF5",
                "protected_b64": "aGVh",
                "signature_b64": "c2ln",
                "tenant_id": "TEN-GRACE",
            }
        ),
    ]


def out_of_order_lines() -> list[dict]:
    """Physical file order 3,1,2 must replay as event_seq 1,2,3."""
    lines = [
        {
            "alg": "RS256",
            "batch_id": "BATCH-OO-1",
            "effective_at_sec": 1000,
            "event_seq": 1,
            "event_type": "KEY_PUBLISH",
            "kid": "k-oo",
            "not_after_sec": 9000,
            "tenant_id": "TEN-OO",
        },
        {
            "batch_id": "BATCH-OO-1",
            "event_seq": 2,
            "event_type": "SIGN_RECORD",
            "issued_at_sec": 2000,
            "kid_used": "k-oo",
            "nonce": "n-oo-1",
            "payload_b64": "cGF5",
            "protected_b64": "aGVh",
            "signature_b64": "c2ln",
            "tenant_id": "TEN-OO",
        },
        {
            "batch_id": "BATCH-OO-1",
            "event_seq": 3,
            "event_type": "SIGN_RECORD",
            "issued_at_sec": 3000,
            "kid_used": "k-oo",
            "nonce": "n-oo-2",
            "payload_b64": "cGF5Mg",
            "protected_b64": "aGVhMg",
            "signature_b64": "c2lnMg",
            "tenant_id": "TEN-OO",
        },
    ]
    stamped = [stamp(line) for line in lines]
    return [stamped[2], stamped[0], stamped[1]]


def nonce_reuse_batch2_lines() -> list[dict]:
    """Second batch reuses nonce from batch 1."""
    return [
        stamp(
            {
                "batch_id": "BATCH-NONCE-2",
                "event_seq": 1,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 5000,
                "kid_used": "k-old",
                "nonce": "n-demo-1",
                "payload_b64": "cGF5b3RoZXI",
                "protected_b64": "aGVhZDM",
                "signature_b64": "c2lnMw",
                "tenant_id": "TEN-DEMO",
            }
        ),
    ]


def mid_batch_bad_crc_lines() -> list[dict]:
    """Valid KEY_PUBLISH then SIGN_RECORD with bad line_crc; ingest must roll back."""
    good = stamp(
        {
            "alg": "RS256",
            "batch_id": "BATCH-MID-1",
            "effective_at_sec": 1000,
            "event_seq": 1,
            "event_type": "KEY_PUBLISH",
            "kid": "k-mid",
            "not_after_sec": 8000,
            "tenant_id": "TEN-MID",
        }
    )
    bad_sign = stamp(
        {
            "batch_id": "BATCH-MID-1",
            "event_seq": 2,
            "event_type": "SIGN_RECORD",
            "issued_at_sec": 2000,
            "kid_used": "k-mid",
            "nonce": "n-mid-1",
            "payload_b64": "cGF5",
            "protected_b64": "aGVh",
            "signature_b64": "c2ln",
            "tenant_id": "TEN-MID",
        }
    )
    bad_sign["line_crc"] = "0000"
    return [good, bad_sign]


def bad_crc_lines() -> list[dict]:
    line = stamp(
        {
            "alg": "RS256",
            "batch_id": "BATCH-BAD-1",
            "effective_at_sec": 1000,
            "event_seq": 1,
            "event_type": "KEY_PUBLISH",
            "kid": "k-bad",
            "not_after_sec": 5000,
            "tenant_id": "TEN-BAD",
        }
    )
    line["line_crc"] = "0000"
    return [line]


def mixed_tenant_lines() -> list[dict]:
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-MIX-1",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k1",
                "not_after_sec": 5000,
                "tenant_id": "TEN-A",
            }
        ),
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-MIX-1",
                "effective_at_sec": 1000,
                "event_seq": 2,
                "event_type": "KEY_PUBLISH",
                "kid": "k2",
                "not_after_sec": 5000,
                "tenant_id": "TEN-B",
            }
        ),
    ]


def mixed_batch_lines() -> list[dict]:
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-MIX-A",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k1",
                "not_after_sec": 5000,
                "tenant_id": "TEN-MIX",
            }
        ),
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-MIX-B",
                "effective_at_sec": 1000,
                "event_seq": 2,
                "event_type": "KEY_PUBLISH",
                "kid": "k2",
                "not_after_sec": 5000,
                "tenant_id": "TEN-MIX",
            }
        ),
    ]


def kid_supersede_lines() -> list[dict]:
    """Same kid republished with later effective_at_sec and extended not_after_sec."""
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-SUPER-1",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k-shared",
                "not_after_sec": 4000,
                "tenant_id": "TEN-SUPER",
            }
        ),
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-SUPER-1",
                "effective_at_sec": 2500,
                "event_seq": 2,
                "event_type": "KEY_PUBLISH",
                "kid": "k-shared",
                "not_after_sec": 12000,
                "tenant_id": "TEN-SUPER",
            }
        ),
        stamp(
            {
                "batch_id": "BATCH-SUPER-1",
                "event_seq": 3,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 11000,
                "kid_used": "k-shared",
                "nonce": "n-super-1",
                "payload_b64": "cGF5",
                "protected_b64": "aGVh",
                "signature_b64": "c2ln",
                "tenant_id": "TEN-SUPER",
            }
        ),
    ]


def export_order_trap_lines() -> list[dict]:
    """issued_at_sec order differs from event_seq order; export must sort by event_seq."""
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-EO-1",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k-eo",
                "not_after_sec": 9000,
                "tenant_id": "TEN-EO",
            }
        ),
        stamp(
            {
                "batch_id": "BATCH-EO-1",
                "event_seq": 2,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 3000,
                "kid_used": "k-eo",
                "nonce": "n-eo-1",
                "payload_b64": "cGF5",
                "protected_b64": "aGVh",
                "signature_b64": "c2ln",
                "tenant_id": "TEN-EO",
            }
        ),
        stamp(
            {
                "batch_id": "BATCH-EO-1",
                "event_seq": 3,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 2000,
                "kid_used": "k-eo",
                "nonce": "n-eo-2",
                "payload_b64": "cGF5Mg",
                "protected_b64": "aGVhMg",
                "signature_b64": "c2lnMg",
                "tenant_id": "TEN-EO",
            }
        ),
    ]


def preseed_sign_only_lines() -> list[dict]:
    """Sign-only batch that reuses a nonce already present in SQLite."""
    return [
        stamp(
            {
                "batch_id": "BATCH-PRE-2",
                "event_seq": 1,
                "event_type": "SIGN_RECORD",
                "issued_at_sec": 6000,
                "kid_used": "k-pre",
                "nonce": "n-preseed",
                "payload_b64": "cGF5",
                "protected_b64": "aGVh",
                "signature_b64": "c2ln",
                "tenant_id": "TEN-PRE",
            }
        ),
    ]


def preseed_bootstrap_lines() -> list[dict]:
    """Bootstrap key for TEN-PRE before manual nonce seeding."""
    return [
        stamp(
            {
                "alg": "RS256",
                "batch_id": "BATCH-PRE-1",
                "effective_at_sec": 1000,
                "event_seq": 1,
                "event_type": "KEY_PUBLISH",
                "kid": "k-pre",
                "not_after_sec": 9000,
                "tenant_id": "TEN-PRE",
            }
        ),
    ]


def duplicate_seq_lines() -> list[dict]:
    base = {
        "alg": "RS256",
        "batch_id": "BATCH-DUPSEQ-1",
        "effective_at_sec": 1000,
        "event_seq": 1,
        "event_type": "KEY_PUBLISH",
        "kid": "k-dup",
        "not_after_sec": 5000,
        "tenant_id": "TEN-DUPSEQ",
    }
    return [stamp(base), stamp({**base, "kid": "k-dup-2"})]


if __name__ == "__main__":
    public = Path(__file__).resolve().parents[1] / "environment" / "app" / "fixtures" / "public"
    write_jsonl(public / "sample_events.jsonl", demo_lines())
