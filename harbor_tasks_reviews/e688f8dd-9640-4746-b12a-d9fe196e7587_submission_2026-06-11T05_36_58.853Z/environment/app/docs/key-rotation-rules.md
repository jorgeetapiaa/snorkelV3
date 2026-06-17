# Key rotation ingest rules

## Event ordering

Decode all JSONL lines, validate CRC and schema, then apply events sorted by ascending `event_seq` (not physical file order).

## Transactions

An ingest file is applied in a single SQLite transaction. Any CRC failure, schema violation, duplicate `(batch_id, event_seq)`, mixed `tenant_id`, or mixed `batch_id` rolls back the entire file.

## Idempotency

Compute SHA-256 of raw file bytes (lowercase hex). If the digest already exists in `ingest_files`, skip inserting new rows and return success without mutation.

## Duplicate event_seq

Within one file, `event_seq` values must be unique across **all** line types (`KEY_PUBLISH` and `SIGN_RECORD` share one sequence space). A duplicate `event_seq` must fail ingest: CLI exit code non-zero, transaction rolled back, no partial rows persisted. Silent skip (`INSERT OR IGNORE`, ignore-on-conflict) is not allowed.

## Mixed tenant and batch guards

All lines in one ingest file must share the same `tenant_id` and the same `batch_id`.

## KEY_PUBLISH supersede (same kid)

`key_rows` has `UNIQUE (tenant_id, kid)`. A later `KEY_PUBLISH` for an existing `kid` must **replace** that row (upsert): update `effective_at_sec`, `not_after_sec`, `alg`, `batch_id`, and `event_seq`. Do not keep the older `not_after_sec` and do not accumulate duplicate in-memory key entries for the same `kid`. Silent `INSERT OR IGNORE` on conflict is not allowed.

## Cross-batch state

When ingesting a file, load existing published keys and known nonces for the tenant from SQLite before applying new lines. Nonce reuse and active-kid checks must include rows from prior successful ingests, not only events in the current file.
