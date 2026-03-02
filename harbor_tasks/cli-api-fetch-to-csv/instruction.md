# CLI API Fetch to CSV (PHP)

Create a PHP CLI script that fetches paginated JSON data from a provided API, transforms it, and exports a CSV file.

## Script location

Create your script at:

- /app/export_activity_csv.php

The verifier will run it with:

- php /app/export_activity_csv.php

## API

A Flask API will be available at http://127.0.0.1:5000 when the verifier runs your script (or use the API_BASE_URL environment variable if set). The API is not accessible during your development session.

Endpoint:

- GET /api/activities?page=N

The API returns paginated results. page is 1-based. You must fetch all pages before transforming.

Response schema:


```json
{
  "users": [
    {
      "id": "<string>",
      "name": "<string>",
      "active": <boolean>,
      "activities": [
        { "type": "<string>", "timestamp": "<string>" }
      ]
    }
  ],
  "page": <number>,
  "total_pages": <number>
}
```


If the same user appears on multiple pages, deduplicate by id and merge activities from all occurrences.

## Requirements

1. Use PHP to fetch data from GET {API_BASE_URL}/api/activities?page=N.
2. Fetch all pages (1 through total_pages) and merge users before filtering.
3. Keep only users where active is true.
4. For each active user, count activities by type into:
   - login_count
   - page_view_count
   - download_count
   - logout_count
5. Missing activity types must be 0.
6. Activity types outside this schema (for example upload or share) should be ignored.
7. Ensure /app/output exists.
8. Write output CSV to /app/output/user_activity.csv.
9. Use PHP fputcsv to write the CSV (including the header and all data rows).

## CSV schema

The CSV must have exactly these columns in this order:

1. user_id
2. user_name
3. login_count
4. page_view_count
5. download_count
6. logout_count

Additional CSV requirements:

- Include a header row with these exact names.
- Use proper CSV escaping for fields containing commas or quotes.
- Use fputcsv for CSV writing. Do not build CSV rows via manual string concatenation.
- Output one row per active user.
- Sort rows by total activity (login_count + page_view_count + download_count + logout_count) descending.
- For ties on total activity, sort by user_name ascending.
- For ties on both total activity and user_name, sort by user_id ascending.
- If a user's name is missing or null, output an empty string in user_name.
- The CSV must end with a single trailing newline after the last row (no extra blank line).

## Environment behavior

- Honor API_BASE_URL if present. Otherwise default to http://127.0.0.1:5000.
- The verifier will run your script multiple times and may delete /app/output between runs.
