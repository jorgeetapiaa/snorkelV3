Build an ETL pipeline plus a small browser dashboard around a paginated Polka HTTP API. The TypeScript ETL program lives at /app/ExportActivityCsv.ts and must be runnable via npx tsx /app/ExportActivityCsv.ts. The React dashboard lives under /app/ui and is served from /app/ui/dist.

The API defaults to http://127.0.0.1:5000 and must honor API_BASE_URL when set. The activities endpoint is GET /api/activities?page=N. The server may not be reachable while you work, so design against the response shape in /app/api_response_schema.json.

The exporter must produce two artifacts when it runs successfully:
- A SQLite database at /app/data/etl.db whose schema matches /app/db_schema.sql, containing every distinct API user and only the activity types listed in /app/csv_schema.txt's count columns.
- A summary CSV at /app/output/user_activity.csv whose header and column order exactly match /app/csv_schema.txt. The CSV holds one row per active user, with counts derived from the persisted SQLite data. Rows are sorted by total activity descending, then user_name ascending, then user_id ascending. Missing or null names appear as the empty string. Counts are plain base-10 integers. The file is UTF-8 with LF line endings, ends with exactly one trailing newline, and has no trailing whitespace on any line.

The exporter must be resilient to API misbehavior without producing partial or corrupt output:
- Recover gracefully from transient API failures and complete successfully when the API recovers on its own.
- Tolerate malformed individual user records in API payloads without crashing or leaking them into the database or CSV.
- Exit non-zero on persistent API failures with a stderr message containing a failure word (error, failed, failure, or fail) plus HTTP context such as a status code or the word "transient".
- Exit non-zero when the API returns a non-JSON body, with stderr containing "malformed JSON" or "invalid JSON".

The browser dashboard at /app/ui is a Vite/React app. Its CSV source is read from the exported constant CSV_URL in /app/ui/src/config.ts, which ships as the placeholder "TODO" and must be set to the API endpoint /api/user-activity.csv exposed by the Polka server (see /app/docs/ui-contract.md and /app/docs/endpoints.md). The built dashboard under /app/ui/dist must reflect that configuration so that, when /app/ui/dist is served and the API is reachable, the page reaches a status of "ready" and renders one table row per active user, with values matching the exported CSV (including escaped names, unicode names, and empty names).

Milestone 1: The exporter exists at /app/ExportActivityCsv.ts and reaches the activities API, honoring API_BASE_URL.

Milestone 2: The exporter consumes the full paginated dataset, recovers from transient API failures, and skips malformed user records so they never appear in the persisted or exported output.

Milestone 3: The exporter persists users and allowed activities into /app/data/etl.db and writes /app/output/user_activity.csv as specified above. Persistent API failures and malformed JSON each cause a non-zero exit with the specified stderr context.

Milestone 4: The exported constant CSV_URL in /app/ui/src/config.ts no longer contains the "TODO" placeholder and instead points at the API endpoint /api/user-activity.csv described in /app/docs/ui-contract.md and /app/docs/endpoints.md. The built dashboard under /app/ui/dist reflects that configuration: when served and loaded in a browser with the API running, the page reports status "ready" and renders one table row per active user with column values matching /app/output/user_activity.csv.
