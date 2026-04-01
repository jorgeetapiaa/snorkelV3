1. Set Up API Connection: Create the TypeScript source file, configure API_BASE_URL, and establish a connection to the custom API by making at least one successful request to the activities endpoint.

2. Implement Data Fetching Functionality: Fetch all paginated pages from the API, retry on transient errors, merge and deduplicate users across pages, skip malformed user records, and write the merged user data to /app/output/user_activity.csv.

3. Persist to SQLite and export a CSV file: Load deduplicated merged users and activities into /app/data/etl.db, compute required activity counts for active users from SQL query results, and write /app/output/user_activity.csv with the required schema, escaping, and sorting. Handle malformed JSON and persistent API failures with clear error messages.
