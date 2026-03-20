# TypeScript Log Parse and Enrichment via Flask API

Create a TypeScript CLI program that parses NDJSON log files and interacts with a Flask API to enrich the data. The pipeline will: (1) parse log files and connect to the API, (2) aggregate activity statistics and fetch user metadata for enrichment, and (3) persist to SQLite and export a CSV with aggregate statistics.

Create your TypeScript source file at /app/ParseLogActivityCsv.ts. The verifier will run it with: npx tsx /app/ParseLogActivityCsv.ts.

Log files are NDJSON at /app/data/logs/*.ndjson (or LOG_DIR env var, default /app/data/logs). Each line is a JSON object: user_id (string), activity_type (string), timestamp (string, optional). Skip malformed lines (invalid JSON, missing user_id or activity_type).

A Flask API will be available at http://127.0.0.1:5000 when the verifier runs your program (or use API_BASE_URL if set). The API provides user enrichment: GET /api/users?page=N. page is 1-based. Fetch all pages to enrich log data with user names and active status.

Response schema:

```json
{
  "users": [
    { "id": "<string>", "name": "<string|null>", "active": <boolean> }
  ],
  "page": <number>,
  "total_pages": <number>
}
```

If the same user appears on multiple pages, deduplicate by id and keep the first valid record (merge name if one is empty).


Milestone 1: Parse Logs and Connect to API. Create /app/ParseLogActivityCsv.ts. Honor API_BASE_URL if present, otherwise default to http://127.0.0.1:5000. Parse NDJSON from the log directory. Establish a connection to the Flask API by making at least one successful request to the users endpoint (GET {API_BASE_URL}/api/users?page=N).


Milestone 2: Aggregate and Enrich. Aggregate activity counts from logs by user_id. Fetch all API pages (1 through total_pages) and merge user metadata. If the API returns transient errors (HTTP 429, 500, 502, 503, 504), retry that page with a short non-zero backoff between 50ms and 2000ms. Skip malformed log lines and malformed API user records (e.g. missing id, wrong type for active). Deduplicate users across API pages by id.


Milestone 3: Persist to SQLite and export CSV. Create /app/data if it does not exist. Create or replace the SQLite database at /app/data/etl.db on each run—do not append to an existing database. Persist only users successfully returned by the API (after skipping malformed records). Persist only activities for those users whose activity_type is login, page_view, download, or logout; exclude other types (e.g. upload, share) and exclude activities for user IDs not in the API user list. Schema: users: user_id (TEXT PRIMARY KEY), user_name (TEXT NOT NULL), active (INTEGER NOT NULL); activities: id (INTEGER PRIMARY KEY AUTOINCREMENT), user_id (TEXT NOT NULL), activity_type (TEXT NOT NULL), timestamp (TEXT). For CSV export, filter to users where active is true. Compute per-user counts from SQLite aggregates: login_count, page_view_count, download_count, logout_count. Missing types must be 0. Ensure /app/output exists. Write output to /app/output/user_activity.csv. If the API returns malformed JSON for a page, exit non-zero and print to stderr an error that includes "malformed JSON" or "invalid JSON". If a page keeps failing with non-transient errors or repeated transient failures, exit non-zero and print to stderr an error that includes both an error word (error, failed, failure, fail) and HTTP/transient context (503, http, status, transient).

CSV schema: columns in order: user_id, user_name, login_count, page_view_count, download_count, logout_count. Header row with these exact names. Proper CSV escaping for commas/quotes. UTF-8. One row per active user. Count columns as plain base-10 integers. Sort by total activity (login_count + page_view_count + download_count + logout_count) descending, then user_name ascending, then user_id ascending. Null/missing name outputs empty string. LF line endings. Single trailing newline. No leading/trailing whitespace.

The verifier may delete /app/output between runs. Use LOG_DIR to specify the log directory (default /app/data/logs). The verifier sets LOG_DIR=/tests where log files are mounted.
