# Java ETL Flask API to CSV

Create a Java CLI program that fetches paginated JSON data from a provided API, transforms it, and exports a CSV file. Implement in two stages: (1) working pipeline, (2) clear failure handling.

## Program location

Create your Java source file at:

- /app/ExportActivityCsv.java

The verifier will compile and run it with:

- javac -cp /usr/share/java/gson.jar /app/ExportActivityCsv.java
- java -cp /app:/usr/share/java/gson.jar ExportActivityCsv

## API

A Flask API will be available at http://127.0.0.1:5000 when the verifier runs your program (or use the API_BASE_URL environment variable if set). The API is not accessible during your development session.

Endpoint:

- GET /api/activities?page=N

The API returns paginated results. page is 1-based. You must fetch all pages before transforming.

Response schema:

```json
{
  "users": [
    {
      "id": "<string>",
      "name": "<string|null>",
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

---

## Milestone 1: Working pipeline

1. Use Java to fetch data from GET {API_BASE_URL}/api/activities?page=N.
2. Fetch all pages (1 through total_pages) and merge users before filtering.
3. Keep only users where active is true.
4. For each active user, count activities by type into:
   - login_count
   - page_view_count
   - download_count
   - logout_count
5. Missing activity types must be 0.
6. Activity types outside this schema (for example upload or share) must be ignored.
7. If the API returns transient errors (HTTP 429, 500, 502, 503, 504), retry that page request with a short backoff and continue processing when it succeeds.
8. If a user record is malformed (for example missing id, wrong type for activities, or wrong object shape), skip that record instead of crashing.
9. Ensure /app/output exists.
10. Write output CSV to /app/output/user_activity.csv.
11. Honor API_BASE_URL if present. Otherwise default to http://127.0.0.1:5000.

---

## Milestone 2: Clear failure handling

12. If the API returns malformed JSON for a page, exit with a non-zero code and print an error message to stderr that explicitly includes either "malformed JSON" or "invalid JSON".
13. If a page request keeps failing with non-transient errors or repeated transient failures, exit with a non-zero code and print an error message to stderr that includes both an error word (for example "error", "failed", "failure", or "fail") and HTTP/transient context (for example "503", "http", "status", or "transient").

---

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
- Write CSV as UTF-8 encoded text.
- Output one row per active user.
- Numeric count columns must be plain base-10 integers (digits only, no spaces, no signs, no decimals).
- Sort rows by total activity (login_count + page_view_count + download_count + logout_count) descending.
- For ties on total activity, sort by user_name ascending.
- For ties on both total activity and user_name, sort by user_id ascending.
- If a user's name is missing or null, output an empty string in user_name.
- Do not add leading/trailing whitespace around header names, user_id, user_name, or numeric values.
- Use LF (`\n`) line endings in the CSV (do not use CRLF `\r\n`).
- The CSV must end with a single trailing newline after the last row (no extra blank line).

## Environment behavior

- Honor API_BASE_URL if present. Otherwise default to http://127.0.0.1:5000.
- The verifier will run your program multiple times and may delete /app/output between runs.
