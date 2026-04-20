Build an ETL pipeline plus a small browser dashboard around a paginated Polka HTTP API under /app, with three components: the exporter, the SQLite/CSV outputs it produces, and the React dashboard that visualizes those outputs.

The exporter contract (run command, output paths, schema, sort order, formatting, and stderr behavior on failures) is in /app/etl-contract.md. The Polka API spec (endpoints, pagination, base URL, and the failure modes injected by tests) is in /app/api-contract.md. The React dashboard contract (configurable CSV source and required visible behavior) is in /app/ui-contract.md. Machine-readable schemas live at /app/api_response_schema.json, /app/db_schema.sql, and /app/csv_schema.txt.

Milestone 1: The exporter exists at /app/ExportActivityCsv.ts and reaches the activities API as described in /app/api-contract.md, honoring API_BASE_URL.

Milestone 2: The exporter consumes the full paginated dataset, recovers from the transient failure modes in /app/api-contract.md, and skips malformed user records so they never appear in the persisted database or exported CSV.

Milestone 3: The exporter produces /app/data/etl.db and /app/output/user_activity.csv exactly as described in /app/etl-contract.md, and exits non-zero with the specified stderr context on persistent failures and on malformed JSON responses.

Milestone 4: The React dashboard under /app/ui is wired and rebuilt as described in /app/ui-contract.md, so that when /app/ui/dist is served and the API is running, the page reports status "ready" and renders one row per active user with values matching /app/output/user_activity.csv.
