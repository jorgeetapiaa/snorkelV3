# Polka API contract

This is a small Polka HTTP service. Its response shape for the activities endpoint is also captured machine-readably in /app/api_response_schema.json.

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | /health | Readiness probe returning { "status": "ok" }. |
| GET | /api/activities?page=N | Paginated user activity payload for the ETL. Includes total_pages so the client can drive pagination from the response. |
| GET | /api/user-activity.csv | The exported CSV at /app/output/user_activity.csv served as text/csv with CORS enabled, for the React dashboard to consume. Returns 404 until the exporter has produced the file. |
| GET | /api/__stats | Request counters for tests; not part of the agent spec. |

## Pagination

- Page size is 2 logical users per page when the seed dataset has at least six users (then total_pages is 3). Smaller seeds yield total_pages = 1.
- Page indices below 1 clamp to 1; above total_pages clamp to total_pages.
- A given user id may appear on more than one page; activities for the same id should be merged across pages.
- Page 2 of a full dataset includes a deliberately malformed user record that must be skipped.

## Failure modes injected by tests

The test harness sets API_MODE on auxiliary server processes to inject specific failures. The exporter is graded on how it survives or surfaces each of these without producing partial output:

- transient_once: first request to page 2 returns HTTP 503 once, then succeeds. The exporter must finish successfully.
- persistent_503: page 2 always returns 503. The exporter must exit non-zero and report the failure on stderr per /app/etl-contract.md.
- timeout_once: the first page 2 request blocks ~3 seconds before responding normally.
- malformed_json_once: the first page 2 request returns HTTP 200 with an invalid JSON body. The exporter must exit non-zero and report this on stderr per /app/etl-contract.md.

## Base URL

Default base URL: http://127.0.0.1:5000. When the API_BASE_URL environment variable is set, the exporter must use that base URL instead. The server binds to 0.0.0.0 and honors the PORT environment variable, defaulting to 5000.
