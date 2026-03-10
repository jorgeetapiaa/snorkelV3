# C++ REST API Data Aggregator

Create a C++ CLI that pulls paginated user activity data from a provided Flask API and exports a deterministic CSV report. This task is about API integration, aggregation logic, and robust failure handling, not scaffolding your own service.

The verifier runs your compiled binary directly and checks output correctness, filtering behavior, pagination/retry behavior, and stderr/error semantics.

## Requirements

- Implement in C++ and create `/app/aggregate_users.cpp`.
- Compile to `/app/aggregate_users`.
- Running `/app/aggregate_users` must produce `/app/output/user_activity.csv`.
- API base URL defaults to `http://127.0.0.1:5000`; honor `API_BASE_URL` when set.
- Call `GET /api/activities?page=N` (1-based) and fetch all pages `1..total_pages`.
- Send header `X-API-Key` on every request, with value from `API_KEY`.
- Missing `API_KEY` must exit non-zero with a clear stderr message.
- Support optional args: `--user-id <id>`, `--start-date <YYYY-MM-DD>`, `--end-date <YYYY-MM-DD>`.
- Invalid date args must exit non-zero and log a clear stderr error.
- Merge users across pages by `id`.
- Keep only users where `active == true`; apply `--user-id` filter after merge.
- Count only `login`, `page_view`, `download`, `logout`; ignore other activity types.
- Deduplicate by `event_id` per `(user_id, activity_type)` before counting.
- Apply date filters to activity timestamps in UTC (inclusive bounds).
- If `name` is null/missing, output empty string.
- CSV header must be exactly: `user_id,user_name,login_count,page_view_count,download_count,logout_count`.
- CSV requirements: UTF-8, LF line endings, exactly one trailing newline, proper CSV escaping.
- Sort rows by total activity desc, then `user_name` asc, then `user_id` asc.
- Create `/app/output` if needed.
- Retry transient HTTP `429`/`503` with short bounded backoff; other non-2xx responses must log stderr and exit non-zero.
