# TypeScript API Data Aggregation

Create a TypeScript CLI program that fetches paginated JSON data from a provided API, transforms it, and exports a JSON file. Implement in two stages: (1) working pipeline, (2) clear failure handling.

## Program location

Create your TypeScript source file at:

- /app/ExportActivityJson.ts

The verifier will run it with:

- npx tsx /app/ExportActivityJson.ts

## API

A FastAPI server will be available at http://127.0.0.1:5000 when the verifier runs your program (or use the API_BASE_URL environment variable if set). The API is not accessible during your development session.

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

1. Use TypeScript to fetch data from GET {API_BASE_URL}/api/activities?page=N.
2. If the API returns transient errors (HTTP 429, 500, 502, 503, 504), retry that page request with a short backoff and continue processing when it succeeds.
3. If a user record is malformed (for example missing id, wrong type for activities, or wrong object shape), skip that record instead of crashing.
4. Fetch all pages (1 through total_pages) and merge users before filtering.
5. Keep only users where active is true.
6. For each active user, count activities by type into:
   - login_count
   - page_view_count
   - download_count
   - logout_count
7. Missing activity types must be 0.
8. Activity types outside this schema (for example upload or share) must be ignored.
9. Sort users by total activity (login_count + page_view_count + download_count + logout_count) descending.
10. For ties on total activity, sort by user_name ascending (lexicographic/code-point order).
11. For ties on both total activity and user_name, sort by user_id ascending (lexicographic order).
12. If a user's name is missing or null, use an empty string for user_name.
13. Write JSON as UTF-8 encoded text.
14. Ensure /app/output exists.
15. Write output JSON to /app/output/user_activity.json with the schema below.
16. Honor API_BASE_URL if present. Otherwise default to http://127.0.0.1:5000.

---

## Milestone 2: Clear failure handling

17. If the API returns malformed JSON for a page, exit with a non-zero code and print an error message to stderr that explicitly includes either "malformed JSON" or "invalid JSON".
18. If a page request keeps failing with non-transient errors or repeated transient failures, exit with a non-zero code and print an error message to stderr that includes both an error word (for example "error", "failed", "failure", or "fail") and HTTP/transient context (for example "503", "http", "status", or "transient").

---

## JSON schema

The output JSON must have this structure:

```json
{
  "users": [
    {
      "user_id": "<string>",
      "user_name": "<string>",
      "login_count": <number>,
      "page_view_count": <number>,
      "download_count": <number>,
      "logout_count": <number>
    }
  ]
}
```

Additional requirements:

- Output one object per active user in the users array.
- Numeric count fields must be integers.

## Environment behavior

- The verifier will run your program multiple times and may delete /app/output between runs.
