# Exporter contract

The exporter at /app/ExportActivityCsv.ts must be runnable via npx tsx /app/ExportActivityCsv.ts and must produce two artifacts on a successful run.

## SQLite database

- Path: /app/data/etl.db
- Schema: matches /app/db_schema.sql exactly.
- Contents: every distinct user observed from the API, plus only the activity types listed as count columns in /app/csv_schema.txt.

## Summary CSV

- Path: /app/output/user_activity.csv
- Header and column order: exactly as in /app/csv_schema.txt.
- Rows: one per active user, with counts derived from the persisted SQLite data.
- Sort: total activity descending, then user_name ascending, then user_id ascending.
- Missing or null names render as the empty string.
- Counts are plain base-10 integers.
- File encoding is UTF-8, line endings are LF, the file ends with exactly one trailing newline, and no line has trailing whitespace.

## Robustness and error reporting

- Recover from transient API failures so a normal run still succeeds when the API recovers on its own.
- Skip malformed individual user records in API payloads without crashing or leaking them into the database or CSV.
- On persistent API failures, exit non-zero and write a stderr message containing a failure word (error, failed, failure, or fail) plus HTTP context (such as a status code or the word "transient").
- When the API returns a non-JSON body, exit non-zero and write a stderr message containing "malformed JSON" or "invalid JSON".
