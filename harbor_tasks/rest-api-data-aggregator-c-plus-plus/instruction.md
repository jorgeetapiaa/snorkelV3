# C++ REST API Data Aggregator

Create a C++ CLI that pulls paginated user activity data from a provided Flask API and exports a deterministic CSV report. This task is about API integration, aggregation logic, and robust failure handling, not scaffolding your own service.

The verifier runs your compiled binary directly and checks output correctness, filtering behavior, pagination/retry behavior, and stderr/error semantics.

## API

A Flask API will be available at `http://127.0.0.1:5000` when the verifier runs your program (or use the `API_BASE_URL` environment variable if set).

Endpoint:

- `GET /api/activities?page=N`

The API returns paginated results. `page` is 1-based. You must fetch all pages before transforming.

Response schema:

```json
{
  "users": [
    {
      "id": "<string>",
      "name": "<string|null>",
      "active": <boolean>,
      "activities": [
        {
          "type": "<string>",
          "timestamp": "<string>",
          "event_id": "<string>"
        }
      ]
    }
  ],
  "page": <number>,
  "total_pages": <number>
}
```

Notes:

- If the same user appears on multiple pages, deduplicate by id and merge activities from all occurrences.
- For duplicate users, scalar user fields (`name`, `active`) are taken from the latest page occurrence for that user.
- Unknown activity `type` values may appear.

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
- When duplicate user records conflict, use the latest occurrence to determine `name` and `active`.
- Keep only users where `active == true`; apply `--user-id` filter after merge.
- Count only `login`, `page_view`, `download`, `logout`; ignore other activity types.
- Deduplicate by `event_id` per `(user_id, activity_type)` before counting.
- Apply date filters to activity timestamps in UTC (inclusive bounds).
- If a page body is malformed JSON, exit non-zero and print a clear stderr message that includes `malformed JSON` or `invalid JSON`.
- If a user record is malformed (for example missing `id`, non-boolean `active`, or non-array `activities`), skip that record instead of crashing.
- If `name` is null/missing, output empty string.
- CSV header must be exactly: `user_id,user_name,login_count,page_view_count,download_count,logout_count`.
- CSV requirements: UTF-8, LF line endings, exactly one trailing newline, proper CSV escaping.
- Sort rows by total activity desc, then `user_name` asc, then `user_id` asc.
- Create `/app/output` if needed.
- Retry transient HTTP `429`/`503` with short bounded backoff; other non-2xx responses must log stderr and exit non-zero.
- If transient retries are exhausted or a non-transient API failure persists, exit non-zero and log clear stderr with error + HTTP context.
