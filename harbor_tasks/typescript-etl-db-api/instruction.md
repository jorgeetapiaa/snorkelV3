# TypeScript ETL Flask API to CSV

Create a TypeScript CLI program that interacts with a Flask API server to extract JSON data. The pipeline will: (1) set up the API connection, (2) retrieve and parse data, and (3) perform transformations before outputting results in a standardized CSV format.

## Program location

Create your TypeScript source file at:

- /app/ExportActivityCsv.ts

The verifier will run it with:

- npx tsx /app/ExportActivityCsv.ts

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

## Milestone 1: Set Up API Connection

1. Create the TypeScript source file at /app/ExportActivityCsv.ts.
2. Honor API_BASE_URL if present. Otherwise default to http://127.0.0.1:5000.
3. Establish a connection to the Flask API by making at least one successful request to the activities endpoint (GET {API_BASE_URL}/api/activities?page=N).

---

## Milestone 2: Retrieve and Parse Data

4. Fetch all pages (1 through total_pages) and merge users before filtering.
5. If the API returns transient errors (HTTP 429, 500, 502, 503, 504), retry that page request with a short non-zero backoff (for example between 50ms and 2000ms) and continue processing when it succeeds.
6. If a user record is malformed (for example missing id, wrong type for activities, or wrong object shape), skip that record instead of crashing.
7. Deduplicate users across pages by id and merge activities from all occurrences.

---

## Milestone 3: persist to SQLite and export a CSV file

8. Create /app/data if it does not exist.
9. Persist the deduplicated merged user data into SQLite at /app/data/etl.db.
10. Use exactly these SQLite tables and columns:
    - users: user_id (TEXT PRIMARY KEY), user_name (TEXT NOT NULL), active (INTEGER NOT NULL)
    - activities: id (INTEGER PRIMARY KEY AUTOINCREMENT), user_id (TEXT NOT NULL), activity_type (TEXT NOT NULL), timestamp (TEXT)
11. After loading data into SQLite, keep only users where active is true.
12. Compute per-user counts so that they match aggregating the persisted SQLite data by activity_type into:
   - login_count
   - page_view_count
   - download_count
   - logout_count
13. Missing activity types must be 0.
14. Activity types outside this schema (for example upload or share) must be ignored.
15. Ensure /app/output exists.
16. Write output CSV to /app/output/user_activity.csv.
17. If the API returns malformed JSON for a page, exit with a non-zero code and print an error message to stderr that explicitly includes either "malformed JSON" or "invalid JSON".
18. If a page request keeps failing with non-transient errors or repeated transient failures, exit with a non-zero code and print an error message to stderr that includes both an error word (for example "error", "failed", "failure", or "fail") and HTTP/transient context (for example "503", "http", "status", or "transient").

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

---

## Environment behavior

- The verifier will run your program multiple times and may delete /app/output between runs.
