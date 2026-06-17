CREATE TABLE IF NOT EXISTS ingest_files (
  file_hash TEXT PRIMARY KEY,
  batch_id TEXT NOT NULL,
  tenant_id TEXT NOT NULL,
  ingested_at INTEGER NOT NULL,
  duplicate_events_skipped INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS key_rows (
  row_id INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id TEXT NOT NULL,
  batch_id TEXT NOT NULL,
  event_seq INTEGER NOT NULL,
  kid TEXT NOT NULL,
  alg TEXT NOT NULL,
  effective_at_sec INTEGER NOT NULL,
  not_after_sec INTEGER NOT NULL,
  UNIQUE (tenant_id, kid)
);

CREATE TABLE IF NOT EXISTS sign_rows (
  row_id INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id TEXT NOT NULL,
  batch_id TEXT NOT NULL,
  event_seq INTEGER NOT NULL,
  kid_used TEXT NOT NULL,
  protected_b64 TEXT NOT NULL,
  payload_b64 TEXT NOT NULL,
  signature_b64 TEXT NOT NULL,
  nonce TEXT NOT NULL,
  issued_at_sec INTEGER NOT NULL,
  signing_input_scope_ok INTEGER NOT NULL,
  kid_active_correct INTEGER NOT NULL,
  within_cert_grace INTEGER NOT NULL,
  nonce_reused INTEGER NOT NULL,
  UNIQUE (batch_id, event_seq)
);

CREATE INDEX IF NOT EXISTS idx_key_rows_tenant ON key_rows (tenant_id, effective_at_sec);
CREATE INDEX IF NOT EXISTS idx_sign_rows_tenant ON sign_rows (tenant_id, event_seq);
