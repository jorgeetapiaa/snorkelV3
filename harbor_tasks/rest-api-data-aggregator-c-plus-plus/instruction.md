# C++ REST API Data Aggregator

Create a C++ CLI program that fetches paginated JSON data from a provided API, transforms it, and exports a CSV file.

## Program location

Create your C++ source file at:

- `/app/aggregate_users.cpp`

The verifier will compile and run it with:

- `g++ -std=c++17 -O2 /app/aggregate_users.cpp -lcurl -o /tmp/aggregate_users_test_bin`
- `/tmp/aggregate_users_test_bin`

Your own workflow may compile to `/app/aggregate_users`, and the verifier also checks that `/app/aggregate_users` exists.

## API

A Flask API will be available at `http://127.0.0.1:5000` when the verifier runs your program (or use the `API_BASE_URL` environment variable if set). The API is not guaranteed to be accessible during your development session.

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

If the same user appears on multiple pages, deduplicate by `id` and merge activities from all occurrences.

## Requirements

1. Implement in C++ and create `/app/aggregate_users.cpp`.
2. Ensure `/app/aggregate_users` is created as an executable artifact.
3. Running your program must produce `/app/output/user_activity.csv`.
4. Honor `API_BASE_URL` if present; otherwise default to `http://127.0.0.1:5000`.
5. Send header `X-API-Key` on every request, with value from environment variable `API_KEY`.
6. If `API_KEY` is missing or empty, exit non-zero and print a clear stderr message.
7. Fetch all pages (`1..total_pages`) and merge users before filtering.
8. For duplicate user records, scalar user fields (`name`, `active`) must come from the latest page occurrence for that user.
9. Keep only users where merged `active == true`.
10. Support optional CLI args:
    - `--user-id <id>`
    - `--start-date <YYYY-MM-DD>`
    - `--end-date <YYYY-MM-DD>`
11. Validate date arguments and ranges; invalid date input must exit non-zero with clear stderr guidance.
12. Apply date filters on activity timestamps in UTC with inclusive bounds.
13. Count only these activity types: `login`, `page_view`, `download`, `logout`.
14. Ignore activity types outside this schema.
15. Deduplicate by `event_id` per `(user_id, activity_type)` before counting.
16. If a page body is malformed JSON, exit non-zero and print stderr that explicitly includes either `malformed JSON` or `invalid JSON`.
17. If a user record is malformed (for example missing `id`, non-boolean `active`, or non-array `activities`), skip that record instead of crashing.
18. If `name` is missing or null, export an empty string for `user_name`.
19. Retry transient HTTP `429` and `503` with short bounded backoff.
20. If retries are exhausted, or a non-transient non-2xx response persists, exit non-zero and print stderr that includes both an error word and HTTP/transient context.
21. Ensure `/app/output` exists before writing output.

## CSV schema

The CSV must have exactly these columns in this order:

1. `user_id`
2. `user_name`
3. `login_count`
4. `page_view_count`
5. `download_count`
6. `logout_count`

Additional CSV requirements:

- Include a header row with these exact names.
- Use proper CSV escaping for fields containing commas or quotes.
- Write CSV as UTF-8 encoded text.
- Output one row per active merged user.
- Numeric count columns must be plain base-10 integers (digits only, no spaces, no signs, no decimals).
- Sort rows by total activity (`login_count + page_view_count + download_count + logout_count`) descending.
- For ties on total activity, sort by `user_name` ascending.
- For ties on both total activity and `user_name`, sort by `user_id` ascending.
- Do not add leading/trailing whitespace around header names, `user_id`, `user_name`, or numeric values.
- Use LF (`\n`) line endings (do not use CRLF `\r\n`).
- The CSV must end with a single trailing newline (no extra blank line).

## Environment behavior

- The verifier may run your program multiple times and may delete `/app/output` between runs.
- The verifier checks pagination/retry behavior using API-side request counters.
