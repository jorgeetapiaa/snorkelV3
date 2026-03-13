# Go API Data Processing

Build a Go CLI client that fetches paginated user activity data from a provided Flask REST API, then writes an aggregated CSV report. The task focuses on real API integration behavior (auth, retries, pagination, and error handling), not spinning up your own API server.

Your program must run as `/app/main.go` and generate `/app/output/user_activity.csv`. During verification, the API is available at `http://127.0.0.1:5000` unless `API_BASE_URL` is set.

## Requirements

### Milestone 1: Build the API Client
- Create `/app/main.go`.
- Read `API_KEY` from the environment and send header `X-API-Key` on every request.
- Default API base URL to `http://127.0.0.1:5000`, but honor `API_BASE_URL` when set.
- Fetch all pages from `GET /api/activities?page=N` (1-based) until `total_pages` is exhausted.
- Retry transient `429` and `503` responses with short bounded backoff.
- If `API_KEY` is missing, exit non-zero and print a clear stderr message.

### Milestone 2: Parse API Data into CSV
- Merge users across pages by `id` before filtering and counting.
- Keep only users with `active == true`.
- Deduplicate activity events by `event_id` per `(user_id, activity_type)` before counting.
- Count only these activity types: `login`, `page_view`, `download`, `logout` (ignore others).
- If user name is missing or null, output empty `user_name`.
- Ensure `/app/output` exists and write `/app/output/user_activity.csv`.
- CSV header must be exactly: `user_id,user_name,login_count,page_view_count,download_count,logout_count`.

### Milestone 3: Automate Data Aggregation
- Support optional temporal filtering: if both `FROM_TS` and `TO_TS` are set (ISO 8601), count only activities with timestamps in the inclusive range `[FROM_TS, TO_TS]`.
- If either `FROM_TS` or `TO_TS` is invalid, exit non-zero and print a clear stderr message.
- Sort rows by total activity (`login+page_view+download+logout`) descending, then `user_name` ascending, then `user_id` ascending.
- Use proper CSV escaping and UTF-8 text output.
- Use LF newlines and end the CSV with exactly one trailing newline.
- For persistent non-transient API failures, exit non-zero and print stderr with HTTP/error context.
