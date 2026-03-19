# Java ETL Custom API to CSV

Create a Java CLI program that interacts with a custom API server to extract JSON data. The pipeline will: (1) set up the API connection, (2) retrieve and parse data, and (3) perform transformations before outputting results in a standardized CSV format.

Create your Java source file at /app/ExportActivityCsv.java. The verifier will compile and run it with: javac -cp /usr/share/java/gson.jar:/usr/share/java/sqlite-jdbc.jar:/usr/share/java/slf4j-api.jar:/usr/share/java/slf4j-nop.jar /app/ExportActivityCsv.java and java -cp /app:/usr/share/java/gson.jar:/usr/share/java/sqlite-jdbc.jar:/usr/share/java/slf4j-api.jar:/usr/share/java/slf4j-nop.jar ExportActivityCsv.

A custom API will be available at http://127.0.0.1:5000 when the verifier runs your program (or use the API_BASE_URL environment variable if set). The API is not accessible during your development session. Endpoint: GET /api/activities?page=N. The API returns paginated results. page is 1-based. You must fetch all pages before transforming.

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


Milestone 1: Set Up API Connection. Create the Java source file at /app/ExportActivityCsv.java. Honor API_BASE_URL if present. Otherwise default to http://127.0.0.1:5000. Establish a connection to the custom API by making at least one successful request to the activities endpoint (GET {API_BASE_URL}/api/activities?page=N).


Milestone 2: Retrieve and Parse Data. Fetch all pages (1 through total_pages) and merge users before filtering. If the API returns transient errors (HTTP 429, 500, 502, 503, 504), retry that page request with a short non-zero backoff between 50ms and 2000ms, and continue processing when it succeeds. If a user record is malformed (for example missing id, wrong type for activities, or wrong object shape), skip that record instead of crashing. Deduplicate users across pages by id and merge activities from all occurrences. Ensure /app/output exists and write the merged user data to /app/output/user_activity.csv with columns user_id, user_name, login_count, page_view_count, download_count, logout_count (one row per active user, with activity counts computed from merged activities).


Milestone 3: persist to SQLite and export a CSV file. Create /app/data if it does not exist. Persist the deduplicated merged user data into SQLite at /app/data/etl.db. The users table must store all deduplicated users regardless of active status. Only persist activities whose activity_type is login, page_view, download, or logout; do not store other activity types (for example upload or share) in the activities table. Use exactly these SQLite tables and columns: users: user_id (TEXT PRIMARY KEY), user_name (TEXT NOT NULL), active (INTEGER NOT NULL); activities: id (INTEGER PRIMARY KEY AUTOINCREMENT), user_id (TEXT NOT NULL), activity_type (TEXT NOT NULL), timestamp (TEXT). For the CSV export, filter to users where active is true. Compute per-user counts so that they match aggregating the persisted SQLite data by activity_type into login_count, page_view_count, download_count, logout_count. Missing activity types must be 0. Activity types outside this schema must be excluded from both SQLite storage and CSV counts. Ensure /app/output exists. Write output CSV to /app/output/user_activity.csv. If the API returns malformed JSON for a page, exit with a non-zero code and print an error message to stderr that explicitly includes either "malformed JSON" or "invalid JSON". If a page request keeps failing with non-transient errors or repeated transient failures, exit with a non-zero code and print an error message to stderr that includes both an error word (for example "error", "failed", "failure", or "fail") and HTTP/transient context (for example "503", "http", "status", or "transient").

CSV schema: The CSV must have exactly these columns in this order: user_id, user_name, login_count, page_view_count, download_count, logout_count. Include a header row with these exact names. Use proper CSV escaping for fields containing commas or quotes. Write CSV as UTF-8 encoded text. Output one row per active user. Numeric count columns must be plain base-10 integers (digits only, no spaces, no signs, no decimals). Sort rows by total activity (login_count + page_view_count + download_count + logout_count) descending. For ties on total activity, sort by user_name ascending. For ties on both total activity and user_name, sort by user_id ascending. If a user's name is missing or null, output an empty string in user_name. Do not add leading/trailing whitespace around header names, user_id, user_name, or numeric values. Use LF line endings in the CSV (do not use CRLF). The CSV must end with a single trailing newline after the last row (no extra blank line).

The verifier will run your program multiple times and may delete /app/output between runs.
