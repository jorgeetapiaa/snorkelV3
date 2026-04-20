# React dashboard contract

The dashboard is a Vite/React app under /app/ui. It is served in production from /app/ui/dist/index.html. Its job is to fetch the exported CSV from the API and render it as a table.

## CSV source

The dashboard fetches the CSV exclusively from a single configurable URL exposed by the React code as a string constant:

- File: /app/ui/src/config.ts
- Exported constant: CSV_URL

The starter ships with the placeholder value "TODO". The dashboard must be configured to load the CSV from the Polka endpoint /api/user-activity.csv served by the API at the default base URL (http://127.0.0.1:5000), and the build under /app/ui/dist must reflect that configuration.

While CSV_URL still contains the placeholder, the page reports a non-ready status and does not render the table.

## Visible behavior when wired correctly

When /app/ui/dist is served and the API is running with /app/output/user_activity.csv present:

- The page reports status "ready" via the visible status indicator.
- The page renders one table row per active user.
- Column headers and row values match the exported CSV exactly, including escaped names, unicode names, and empty names.
