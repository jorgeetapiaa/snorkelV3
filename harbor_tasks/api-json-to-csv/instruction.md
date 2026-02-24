Develop a Python script that interacts with a provided Flask API to fetch JSON data containing user activity records. The script will transform this data into a structured CSV format, filtering out inactive users and aggregating activity counts by user. The output will be saved as a CSV file for further analysis.

## API

A Flask API is available at `http://127.0.0.1:5000` (or use the `API_BASE_URL` environment variable if set).

**Endpoint:** `GET /api/activities`

**Response schema:**
```json
{
  "users": [
    {
      "id": "<string>",
      "name": "<string>",
      "active": <boolean>,
      "activities": [
        { "type": "<string>", "timestamp": "<string>" },
        ...
      ]
    }
  ]
}
```

## Requirements

1. **Script location:** Create a Python script at `/app/export_activity_csv.py`.

2. **API interaction:** Fetch user activity data from `GET {API_BASE_URL}/api/activities` (default base URL: `http://127.0.0.1:5000`). Use the `requests` library for HTTP requests.

3. **Filtering:** Filter out users where `active` is `false`. Only include active users in the output.

4. **Aggregation:** For each active user, compute the total number of activities (the length of the `activities` array).

5. **Output:** Write the result to `/app/output/user_activity.csv`.

## CSV Schema

The output CSV must have exactly these columns in this order:

| Column         | Description                          |
|----------------|--------------------------------------|
| `user_id`      | The user's `id` from the API         |
| `user_name`    | The user's `name` from the API       |
| `activity_count` | Number of activities for that user |

- Use a header row with these exact column names.
- Use standard CSV formatting (comma-separated, proper escaping for fields containing commas or quotes).
- Some user names may contain commas or apostrophes; use the `csv` module's writer to escape them correctly.
- Rows should be for active users only, one row per user.
- Column order must be: `user_id`, `user_name`, `activity_count`.

## Dependencies

- Use `requests` for HTTP requests (available in the environment).
- Use the standard library `csv` module for writing the CSV file.

## Output Directory

Ensure `/app/output` exists before writing. Create it if necessary (e.g., with `os.makedirs("/app/output", exist_ok=True)`).
