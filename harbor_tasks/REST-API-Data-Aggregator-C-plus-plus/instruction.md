# C++ REST API Data Aggregator with CSV Output

Build a C++ command-line program that fetches paginated user activity data from a provided REST API, aggregates it, and writes a strict CSV output.

## What You Must Create

1. Create a C++ source file at `/app/aggregate_users.cpp`.
2. Compile it into an executable at `/app/aggregate_users`.
3. Running `/app/aggregate_users` must generate `/app/output/user_activity.csv`.

The verifier will run your binary directly. Your implementation must be in C++.

## API

During tests, a Flask API is available at:
- default base URL: `http://127.0.0.1:5000`
- overridable with `API_BASE_URL` environment variable

Authentication:
- send `X-API-Key` on every request
- value comes from `API_KEY` environment variable

Endpoint:
- `GET /api/activities?page=N` (1-based page index)

Response JSON:

```json
{
  "users": [
    {
      "id": "<string>",
      "name": "<string|null>",
      "active": "<boolean>",
      "activities": [
        {
          "type": "<string>",
          "timestamp": "<ISO-8601 UTC string>",
          "event_id": "<string>"
        }
      ]
    }
  ],
  "page": "<number>",
  "total_pages": "<number>"
}
```

You must fetch all pages (`1..total_pages`) before aggregation.

## Required CLI Arguments

Your binary must support these optional filters:
- `--user-id <id>`: include only that user id
- `--start-date <YYYY-MM-DD>`: include only activities on/after this date (UTC)
- `--end-date <YYYY-MM-DD>`: include only activities on/before this date (UTC)

If date arguments are invalid, exit non-zero and print a clear error to stderr.

## Aggregation Rules

1. Merge users by `id` across pages.
2. Keep only `active == true` users.
3. Apply `--user-id` filter after merge.
4. Count activity types per user into:
   - `login_count`
   - `page_view_count`
   - `download_count`
   - `logout_count`
5. Ignore activity types not listed above.
6. Deduplicate activities by `event_id` per `(user_id, type)` before counting.
7. Apply date filtering (if provided) using activity timestamps (UTC).
8. If `name` is missing or null, output empty string.

## CSV Output Requirements

Write to `/app/output/user_activity.csv`.

Header must be exactly:
- `user_id,user_name,login_count,page_view_count,download_count,logout_count`

Requirements:
- UTF-8 encoding
- LF line endings
- exactly one trailing newline at EOF
- proper CSV escaping for commas/quotes in fields
- one row per included user
- stable deterministic sorting:
  1. total activity (`login+page_view+download+logout`) descending
  2. `user_name` ascending
  3. `user_id` ascending

Create `/app/output` if it does not exist.

## Error Handling

- Missing `API_KEY`: exit non-zero and print clear stderr message.
- HTTP 429/503: retry with short backoff and bounded attempts.
- Other non-2xx API errors: log to stderr and exit non-zero.

## Notes

- Do not run your own API server; tests provide it.
- Use the provided API responses to compute output (no hardcoded rows).
