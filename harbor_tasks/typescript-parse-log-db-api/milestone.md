1. Parse Logs and Connect to API: Create the TypeScript source file, configure API_BASE_URL, parse JSON log files in /app/data/logs/, and establish a connection to the Flask API by making at least one successful request to the users endpoint.

2. Aggregate and Enrich: Parse all log files, aggregate activity counts by user_id, call the API for each unique user to enrich with name and active status, retry on transient errors, skip malformed API responses, and write the merged user data to /app/output/user_activity.csv.

3. Persist to SQLite and Export CSV: Load aggregated enriched users and activities into /app/data/etl.db, compute required activity counts for active users from SQL query results, and write /app/output/user_activity.csv with the required schema, escaping, and sorting. Handle malformed JSON and persistent API failures with clear error messages.
