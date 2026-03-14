# Go API Data Processing

Build a Go CLI client that fetches paginated user and activity data from a provided Flask REST API, then writes an aggregated CSV report. The task focuses on real API integration behavior (auth, retries, pagination, multi-endpoint orchestration, and error handling), not spinning up your own API server.

Your program must run as /app/main.go and generate /app/output/user_activity.csv. During verification, the API is available at http://127.0.0.1:5000 unless API_BASE_URL is set.

## API

Read API_KEY from the environment and send header X-API-Key on every request. Default API base URL to http://127.0.0.1:5000, but honor API_BASE_URL when set.

### Endpoint 1: GET /api/users?page=N

Returns paginated user metadata. page is 1-based. Fetch all pages (1 through total_pages).

Response schema:

```json
{
  "users": [
    {
      "id": "<string>",
      "name": "<string|null>",
      "active": <boolean>
    }
  ],
  "page": <number>,
  "total_pages": <number>
}
```

### Endpoint 2: GET /api/activities?page=N

Returns paginated activities. page is 1-based. Fetch all pages (1 through total_pages). total_pages may differ from the users endpoint.

Response schema:

```json
{
  "activities": [
    {
      "user_id": "<string>",
      "event_id": "<string>",
      "type": "<string>",
      "timestamp": "<string>"
    }
  ],
  "page": <number>,
  "total_pages": <number>
}
```

### Join semantics

- Use /api/users as the canonical source for user id, name, and active status.
- Join activities to users by user_id. Include only users with active == true in the output.
- Users that appear in activities but not in /api/users: use empty user_name and active=false (exclude from output).
- Users that appear in /api/users with active=true but have no activities: include in output with zero counts.
- Merge activities by user_id before deduplication and counting.

## Requirements

### Milestone 1: Build the API Client
- Create /app/main.go.
- Read API_KEY from the environment and send header X-API-Key on every request.
- Default API base URL to http://127.0.0.1:5000, but honor API_BASE_URL when set.
- Fetch all pages from both GET /api/users?page=N and GET /api/activities?page=N (1-based) until each endpoint's total_pages is exhausted.
- Fetch pages concurrently with bounded concurrency: at most 5 in-flight requests per endpoint (e.g., use goroutines with a semaphore or worker pool).
- Retry transient 429 and 503 responses with short backoff and a bounded number of attempts. When 429 includes a Retry-After header (seconds), wait at least that many seconds before retrying instead of using fixed backoff. When Retry-After is absent, use exponential backoff.
- If a request keeps failing with non-transient errors or repeated transient failures, exit non-zero and print an error message to stderr that includes both an error word (e.g., "error", "failed", "failure") and HTTP/API context (e.g., "503", "http", "status").
- If API_KEY is missing, exit non-zero and print a clear stderr message.

### Milestone 2: Parse API Data into CSV
- Join activities to users by user_id (users from /api/users are canonical).
- Keep only users with active == true.
- Deduplicate activity events by event_id per (user_id, activity_type) before counting.
- Count only these activity types: login, page_view, download, logout (ignore others).
- If user name is missing or null, output empty user_name.
- Ensure /app/output exists and write /app/output/user_activity.csv.
- CSV header must be exactly: user_id,user_name,login_count,page_view_count,download_count,logout_count.

### Milestone 3: Automate Data Aggregation
- Support optional temporal filtering: if both FROM_TS and TO_TS are set (ISO 8601), count only activities with timestamps in the inclusive range [FROM_TS, TO_TS]. If FROM_TS or TO_TS is set, it must be valid ISO 8601. If the format is invalid, exit with non-zero and a clear stderr message.
- Sort rows by total activity (login+page_view+download+logout) descending, then user_name ascending, then user_id ascending.
- Use proper CSV escaping and UTF-8 text output.
- Use LF newlines and end the CSV with exactly one trailing newline.
- For persistent non-transient API failures, exit non-zero and print stderr with HTTP/error context.
