# TypeScript Log Parse and Enrichment via Flask API

Create a TypeScript CLI program that parses NDJSON log files and interacts with a Flask API to enrich the data. The pipeline will: (1) parse log files and connect to the API, (2) aggregate activity statistics and fetch user metadata for enrichment, and (3) persist to SQLite and export a CSV with aggregate statistics.

Create your TypeScript source file at /app/ParseLogActivityCsv.ts. The verifier will run it with: npx tsx /app/ParseLogActivityCsv.ts.

Log files are NDJSON at /app/data/logs/*.ndjson (or LOG_DIR env var, default /app/data/logs). Each line is a JSON object: user_id (string), activity_type (string), timestamp (string, optional). Skip malformed lines (invalid JSON, missing user_id or activity_type).

A Flask API will be available at http://127.0.0.1:5000 when the verifier runs your program (or use API_BASE_URL if set). The API provides user enrichment: GET /api/users?page=N. page is 1-based. Fetch all pages to enrich log data with user names and active status.

Response schema:

```json
{
  "users": [
    { "id": "<string>", "name": "<string|null>", "active": <boolean> }
  ],
  "page": <number>,
  "total_pages": <number>
}
```

If the same user appears on multiple pages, deduplicate by id and keep the first valid record (merge name if one is empty).

Milestone 1: Parse Logs and Connect to API. Create /app/ParseLogActivityCsv.ts. Honor API_BASE_URL if present, otherwise default to http://127.0.0.1:5000. Parse NDJSON from the log directory. Establish a connection to the Flask API by making at least one successful request to the users endpoint (GET {API_BASE_URL}/api/users?page=N).
