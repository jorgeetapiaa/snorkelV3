# API-to-CSV

Develop a Python script that interacts with a provided Flask API to fetch JSON data containing user activity records. The script will transform this data into a structured CSV format, filtering out inactive users and aggregating activity counts by user. The output will be saved as a CSV file for further analysis.

## API

A Flask API will be available when the tests are run, but it is not accessible while you are writing your solution code. During test execution it will be reachable at http://127.0.0.1:5000 (or use the API_BASE_URL environment variable if set).

Authentication: the API requires an `X-API-Key` header on each request. The key value must come from the `API_KEY` environment variable.

Endpoint: GET /api/activities?page=N

The API returns paginated results. Use the page query parameter (1-based). Fetch all pages before processing.

Response schema:

```json
{
  "users": [
    {
      "id": "<string>",
      "name": "<string>",
      "active": <boolean>,
      "activities": [
        { "type": "<string>", "timestamp": "<string>", "event_id": "<string>" },
        ...
      ]
    }
  ],
  "page": <number>,
  "total_pages": <number>
}
```

Fetch all pages (page=1 through total_pages) and merge users before filtering and aggregating. If the same user appears on multiple pages, deduplicate by user id and merge activities from all occurrences (keep one output row per user).

Deduplicate activities by event_id before counting. If the same event_id appears multiple times for a user (e.g., after merging across pages or due to replicated data), count it only once per type.


## Requirements

1. Script location: Create a Python script at /app/export_activity_csv.py.

2. API interaction: Fetch user activity data from GET {API_BASE_URL}/api/activities?page=N (default base URL: http://127.0.0.1:5000). The API is paginated. Fetch all pages (page=1, 2, ... up to total_pages) and merge the users. Use the requests library for HTTP requests. Do not implement or run your own local API server on port 5000. Tests provide the API service.

3. Authentication: Read API_KEY from the environment and send it in the `X-API-Key` header for every API request. Missing or invalid auth returns HTTP 401.

4. Resilience: The API may return transient HTTP 429/503 errors. Retry transient failures with short backoff and a bounded number of attempts.

5. Filtering: Filter out users where active is false. Only include active users in the output.

6. Aggregation: For each active user, count activities by type. The output must have one column per activity type: login_count, page_view_count, download_count, logout_count. Missing types = 0. Activity types not in this schema (e.g., upload, share, comment) may be ignored.

7. Temporal filtering (optional): If FROM_TS and TO_TS environment variables are set (ISO 8601 format, e.g. 2025-02-24T08:00:00Z), only count activities whose timestamp falls within [FROM_TS, TO_TS] inclusive. If either is unset, count all activities. If the format is invalid, exit with non-zero and a clear stderr message.

8. Output: Write the result to /app/output/user_activity.csv.

## CSV Schema

The output CSV must have exactly these columns in this order:

| Column           | Description                              |
|------------------|------------------------------------------|
| user_id          | The user's id from the API               |
| user_name        | The user's name from the API (empty string if missing or null) |
| login_count      | Number of login activities               |
| page_view_count  | Number of page_view activities           |
| download_count   | Number of download activities            |
| logout_count     | Number of logout activities              |

- Use a header row with these exact column names.
- Use standard CSV formatting (comma-separated, proper escaping for fields containing commas or quotes).
- Some user names may contain commas or apostrophes. Use the csv module's writer to escape them correctly.
- Rows should be for active users only, one row per user.
- Column order must be: user_id, user_name, login_count, page_view_count, download_count, logout_count.
- For each activity type not present for a user, use 0.
- If a user's name is missing or null, output an empty string for user_name.

- Rows must be sorted by total activity (login_count + page_view_count + download_count + logout_count) descending. For ties, sort by user_name ascending. For ties on both total activity and user_name, sort by user_id ascending.

## Dependencies

- Use requests for HTTP requests (available in the environment).
- Use the standard library csv module for writing the CSV file.

## Output Directory

Ensure /app/output exists before writing. Create it if necessary.

## File Format

The CSV file must end with a single newline after the last data row (no extra blank line).
