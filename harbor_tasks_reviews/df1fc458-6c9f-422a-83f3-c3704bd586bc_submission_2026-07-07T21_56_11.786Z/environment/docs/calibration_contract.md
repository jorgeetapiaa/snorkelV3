# Radiometer uncertainty service contract

This service consumes a TOML run configuration, calls the configured spectra endpoint, computes a weighted quadratic calibration fit, and persists an audit ledger. The long-form calibration dossier in /app/environment/docs/calibration_dossier.md supplies the metrology context for why uncertainty propagation, correlated measurements, interpolation/fitting discipline, and persistent audit trails are required. This file defines the machine contract for the executable.

## Configuration model

The executable is invoked as /app/build/radiocal-run --config <absolute TOML path> with an optional --rebuild flag. The TOML document must contain run, api, fit, and output tables. Required run fields are run_id, generation, and mode. mode must be production. run_id is a stable identifier made from ASCII letters, digits, dot, underscore, and hyphen, with length 3 to 64. generation is a positive integer and must match the spectra response generation.

The api table contains endpoint, token_env, tls_verify, retry_limit, connect_timeout_ms, retry_backoff_ms, and redact_tokens. The endpoint must end with /v2/spectra. HTTPS endpoints are normal production endpoints. HTTP endpoints are allowed only for 127.0.0.1 or localhost fixture servers. tls_verify must be true, retry_limit must be between 0 and 3 inclusive, connect_timeout_ms must be between 100 and 5000 inclusive, retry_backoff_ms must be between 0 and 2000 inclusive, and redact_tokens must be true. Tokens are read only from the environment variable named by token_env; literal token fields in the TOML are not valid configuration.

The fit table contains min_points, max_reduced_chi2, max_condition, sigma_floor, and dedup_rule. min_points must be at least 6, max_reduced_chi2 must be greater than 0 and no greater than 3, max_condition must be greater than 1 and no greater than 1e12, sigma_floor must be positive, and dedup_rule must be last-valid-wins. The output table contains database, canonical_json, and state_dir. All output paths must be absolute paths under /app/run, must not contain parent traversal segments, and the state directory must be separate from the database and canonical JSON file paths.

## Spectra response model

The service sends a POST request to the endpoint with Authorization: Bearer <token> when the token environment variable is set. Logs must never contain the bearer value. A successful response is a JSON object with run_id, generation, and observations. Each observation has seq, wavelength_nm, signal, uncertainty, and quality. Valid observations have quality accepted, seq > 0, generation equal to the configured generation, wavelength_nm from 250.0 through 2400.0, signal > 0, and uncertainty > 0. If uncertainty is below sigma_floor, sigma_floor is used as the fitted sigma. Malformed or invalid observations are recorded as invalid rows and do not participate in the fit.

Duplicate valid observations are resolved by wavelength_nm after validation. For the same wavelength, the valid observation with the greatest seq wins; if the same seq appears again for that wavelength, the later record in the response wins. Superseded valid duplicates are counted as duplicates but are not invalid rows. Accepted observations are sorted by wavelength_nm ascending before fitting, database insertion, and canonical JSON serialization.

## Fit and rejection rules

The fit model is y = beta0 + beta1 * x + beta2 * x^2, where x = (wavelength_nm - 555.0) / 1000.0 and weights are 1 / sigma^2. The service must compute beta0, beta1, beta2, fitted values, residuals, chi-square, reduced chi-square, and a deterministic condition estimate for the weighted normal matrix. Degrees of freedom are observation_count - 3. A run is rejected if there are fewer than min_points accepted observations after deduplication, degrees of freedom are not positive, reduced chi-square is greater than max_reduced_chi2, or the condition estimate is greater than max_condition.

## SQLite ledger

A successful run creates or replaces the configured SQLite database. It contains runs, observations, invalid_observations, and config_audit tables. The runs row records run_id, generation, config_fingerprint, source_digest, output_digest, status, observation_count, invalid_count, duplicate_count, reduced_chi2, condition_estimate, and created_utc. created_utc is deterministic and uses 1970-01-01T00:00:00Z. The observations table contains one row per accepted post-deduplication observation with signal, sigma_used, fitted signal, residual, and weight. The invalid_observations table records rejected source records with source_index and reason. The config_audit table records the normalized security and fit settings used for the run.

## Canonical JSON and digests

A successful run also writes canonical_json. The JSON must be deterministic: UTF-8, no trailing spaces, newline terminated, sorted top-level object keys, observations sorted by wavelength, and floating-point values formatted with exactly six digits after the decimal point. output_digest is a lowercase 16-character hexadecimal FNV-1a digest of the exact canonical JSON bytes before the final newline. source_digest is the same digest algorithm over the response body bytes. config_fingerprint is the digest of normalized configuration key/value lines ordered by key.

## State and cleanup

After a successful run, state_dir/checkpoint.json records schema_version, run_id, generation, config_fingerprint, source_digest, output_digest, and status complete. A rerun without --rebuild and with matching checkpoint, config fingerprint, source digest, database path, and canonical JSON path exits successfully without appending duplicate database rows. If an existing checkpoint for the same run_id has a different config fingerprint or source digest, the run is rejected unless --rebuild is supplied. With --rebuild, the database, canonical JSON, and checkpoint are regenerated and must be byte-for-byte equivalent when the input response and config are unchanged.

Rejected runs must not leave successful-looking output. Temporary files with .tmp suffix are removed on every rejection. If there is no complete matching checkpoint, the configured database, canonical JSON, and incomplete checkpoint are removed. If there is a complete but conflicting checkpoint, the previous complete artifacts are preserved and no replacement artifacts are promoted.

## Visible status strings

The service writes failure status strings to stderr and resume status strings to stdout. Configuration validation failures use invalid_config:<field>, including invalid_config:output_scope for any database, canonical_json, or state_dir path that is outside /app/run or contains parent traversal. Statistical fit rejection uses fit_rejected:<reason>, including fit_rejected:reduced_chi2 when reduced chi-square exceeds max_reduced_chi2. A completed checkpoint that matches run_id but conflicts on config_fingerprint or source_digest is rejected with state_conflict unless --rebuild is supplied. A successful no-op resume prints exactly resume:complete on stdout. A successful fresh run prints complete:<run_id>:<output_digest> on stdout. Bearer token values must never be printed.

