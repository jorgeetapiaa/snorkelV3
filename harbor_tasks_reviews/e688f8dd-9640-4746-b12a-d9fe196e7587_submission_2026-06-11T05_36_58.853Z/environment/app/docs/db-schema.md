# Database schema

SQLite path default: `/app/data/jws.db`.

See `/app/migrations/001_init.sql` for DDL.

## ingest_files

| Column | Type | Notes |
|--------|------|-------|
| file_hash | TEXT PK | SHA-256 of raw file bytes |
| batch_id | TEXT | |
| tenant_id | TEXT | |
| ingested_at | INTEGER | unix seconds |
| duplicate_events_skipped | INTEGER | always 0 for this task |

## key_rows

Unique on `(tenant_id, kid)`. A later `KEY_PUBLISH` for the same `kid` must upsert (replace `effective_at_sec`, `not_after_sec`, `alg`, `batch_id`, `event_seq`). `INSERT OR IGNORE` on conflict is not allowed.

## sign_rows

Unique on `(batch_id, event_seq)` for signature rows only. Ingest must still reject duplicate `event_seq` anywhere in the same JSONL file (including duplicate `KEY_PUBLISH` lines) with exit code 1 and full rollback — not by relying on silent SQL ignore.

Boolean flags stored as INTEGER 0/1.
