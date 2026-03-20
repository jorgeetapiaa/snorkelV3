1. Parse Logs and Connect to API: Create the TypeScript source file, configure API_BASE_URL, parse NDJSON log files, and establish a connection to the Flask API by making at least one successful request to the users endpoint.

2. Aggregate and Enrich: Aggregate activity counts from log files by user_id, fetch all paginated pages from the API for user metadata, retry on transient errors, merge and deduplicate users across pages, and skip malformed log lines and malformed API user records.

3. Persist to SQLite and export CSV: Load deduplicated users and activities into /app/data/etl.db, compute required activity counts for active users from SQL query results, and write /app/output/user_activity.csv with the required schema, escaping, and sorting. Handle malformed JSON and persistent API failures with clear error messages.
