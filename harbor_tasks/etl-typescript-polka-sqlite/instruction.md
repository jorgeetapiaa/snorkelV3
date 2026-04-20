Write a TypeScript ETL program at /app/ExportActivityCsv.ts (runnable via npx tsx /app/ExportActivityCsv.ts) that pulls user activity data from a paginated Polka HTTP API, persists it into SQLite, and exports a summary CSV for active users.

The API defaults to http://127.0.0.1:5000 but honors API_BASE_URL when set. The server may not be reachable while you work, so implement against the response schema in /app/api_response_schema.json. The endpoint is GET /api/activities?page=N.

Users may appear across pages. Deduplicate by id and merge their activities. Skip malformed user records. Retry transient HTTP errors (429, 500, 502, 503, 504). Persist all deduplicated users to /app/data/etl.db following the schema in /app/db_schema.sql. Only persist activities whose type is login, page_view, download, or logout.

Write /app/output/user_activity.csv using the columns defined in /app/csv_schema.txt. One row per active user, counts aggregated from the persisted SQLite data. Sort by total activity descending, user_name ascending, user_id ascending for ties. Null or missing names become empty strings. Counts must be plain integers, use LF line endings, end the file with a single trailing newline, and do not add trailing whitespace to any line. Write the CSV as UTF-8. If the API returns malformed JSON, exit non-zero with stderr including "malformed JSON" or "invalid JSON". On persistent transient failures, exit non-zero with stderr containing an error word (error, failed, failure, or fail) plus HTTP context like the status code or "transient".

Milestone 1: Create /app/ExportActivityCsv.ts and establish a connection to the Polka API by making a successful request to the activities endpoint, honoring API_BASE_URL.

Milestone 2: Retrieve and parse all paginated data. Handle transient error retries, skip malformed records, and deduplicate users by merging activities across pages.

Milestone 3: Persist users and filtered activities into /app/data/etl.db, then export the summary CSV to /app/output/user_activity.csv. Handle malformed JSON and persistent API failures with clear error messages on stderr.
