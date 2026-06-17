# JSONL event format

Each line is one JSON object. Field `line_crc` is CRC-16/CCITT-FALSE (poly `0x1021`, init `0xFFFF`) over the canonical JSON bytes of the object **without** the `line_crc` key. Canonical JSON uses lexicographically sorted object keys, compact separators, UTF-8 encoding.

## Shared fields

| Field | Type | Required |
|-------|------|----------|
| `event_type` | string | yes |
| `tenant_id` | string | yes |
| `event_seq` | integer | yes |
| `batch_id` | string | yes |
| `line_crc` | string (4 hex) | yes |

All lines in one ingest file must share the same `tenant_id` and `batch_id`. `event_seq` must be unique across all line types in the file; duplicates fail ingest with exit code `1` and full rollback (`/app/docs/key-rotation-rules.md`). Ingest applies lines in ascending `event_seq` order, not physical file order.

## KEY_PUBLISH

| Field | Type | Required |
|-------|------|----------|
| `kid` | string | yes |
| `alg` | string | yes |
| `effective_at_sec` | integer | yes |
| `not_after_sec` | integer | yes |

## SIGN_RECORD

| Field | Type | Required |
|-------|------|----------|
| `kid_used` | string | yes |
| `protected_b64` | string | yes |
| `payload_b64` | string | yes |
| `signature_b64` | string | yes |
| `nonce` | string | yes |
| `issued_at_sec` | integer | yes |

`protected_b64` and `payload_b64` are the base64url-encoded JWS protected header and payload segments (no padding).
