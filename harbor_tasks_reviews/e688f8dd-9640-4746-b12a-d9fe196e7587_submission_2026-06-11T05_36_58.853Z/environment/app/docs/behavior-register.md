# Graded behaviors (normative index)

| ID | Required behavior | Normative detail |
|----|-------------------|------------------|
| BR-001 | Public sample ingests and exports rotation audit JSON | `/app/docs/audit-report-schema.md`, `/app/fixtures/public/sample_events.jsonl` |
| BR-002 | Re-ingesting identical file bytes is idempotent | `/app/docs/key-rotation-rules.md` § File idempotency |
| BR-003 | Active kid uses greatest `effective_at_sec`, not lexicographic kid | `/app/docs/jws-signing-rules.md` § Active kid |
| BR-004 | `within_cert_grace` inside `not_after_sec + expiry_grace_sec` | `/app/docs/jws-signing-rules.md` § Certificate expiry grace |
| BR-005 | Past grace window: `within_cert_grace` false | `/app/docs/jws-signing-rules.md` § Certificate expiry grace |
| BR-006 | Replay sorts by `event_seq`, not physical file order | `/app/docs/key-rotation-rules.md` § Event order |
| BR-007 | Nonce reuse across batches and pre-seeded SQLite rows | `/app/docs/jws-signing-rules.md` § Nonce reuse |
| BR-008 | `line_crc` failure rolls back entire file ingest | `/app/docs/event-format.md`, `/app/docs/cli-contract.md` |
| BR-009 | Mixed `tenant_id` or `batch_id` rejected | `/app/docs/key-rotation-rules.md` |
| BR-010 | Duplicate `event_seq` rolls back ingest | `/app/docs/key-rotation-rules.md` |
| BR-011 | Same `kid` republish upserts `not_after_sec` | `/app/docs/key-rotation-rules.md` § KEY_PUBLISH |
| BR-012 | Export `signatures` sorted by `event_seq` | `/app/docs/audit-report-schema.md` |
| BR-013 | `signing_input_scope_ok` uses two-part RFC 7515 scope | `/app/docs/jws-signing-rules.md` § Signing input scope |
| BR-014 | `audit_hash` payload has no trailing newline | `/app/docs/audit-report-schema.md` § audit_hash |
| BR-015 | Rebuild after `/app/src` edits via `/app/scripts/rebuild.sh` | `/app/docs/cli-contract.md` |
