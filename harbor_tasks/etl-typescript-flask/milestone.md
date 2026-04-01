1. Set Up API Connection: Create the TypeScript source file, configure API_BASE_URL, and establish a connection to the Flask API by making at least one successful request to the activities endpoint.

2. Implement Data Fetching Functionality: Fetch all paginated pages from the API, retry on transient errors, merge and deduplicate users across pages, and skip malformed user records.

3. exports a CSV file: Transform the fetched data (filter active users, count activities), output to /app/output/user_activity.csv with the required schema, escaping, and sorting. Handle malformed JSON and persistent API failures with clear error messages.
