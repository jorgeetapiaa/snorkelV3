# Audit report schema

Written JSON path: `/app/output/jws-rotation-audit.json` (or `--out`).

## Top-level object field order

1. `tenant_id` (string)
2. `keys` (array)
3. `signatures` (array)
4. `stats` (object)
5. `audit_hash` (string, lowercase hex SHA-256)

## keys[] element field order

1. `kid`
2. `alg`
3. `effective_at_sec`
4. `not_after_sec`

Sorted by `effective_at_sec` ascending, then `kid` ascending.

## signatures[] element field order

1. `event_seq`
2. `kid_used`
3. `nonce`
4. `issued_at_sec`
5. `signing_input_scope_ok`
6. `kid_active_correct`
7. `within_cert_grace`
8. `nonce_reused`

Sorted by `event_seq` ascending.

## stats object field order

1. `key_count`
2. `signature_count`
3. `nonce_reuse_count`
4. `duplicate_events_skipped`

## audit_hash

SHA-256 over UTF-8 bytes of indented JSON containing only `tenant_id`, `keys`, `signatures`, and `stats` in the field orders above. **No trailing newline** inside the hash payload. The written file may end with a single trailing newline after the full document.
