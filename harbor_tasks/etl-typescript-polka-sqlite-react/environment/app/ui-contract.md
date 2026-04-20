# React dashboard contract

The dashboard is a Vite/React app under /app/ui. It is served in production from the static build at /app/ui/dist/index.html. Its job is to fetch the exported CSV from the API and render it as a table.

## Hosting model

The dashboard and the API run on different origins at test time and in production:

- The static dashboard is served from a host such as http://127.0.0.1:3000.
- The Polka API serves the CSV from a different origin (default http://127.0.0.1:5000) as documented in /app/api-contract.md.

Because of this, every CSV fetch from the dashboard is a cross-origin request. The dashboard must request the CSV using an absolute URL that includes the API origin (scheme, host, and port). A path-only or root-relative value such as /api/user-activity.csv resolves against the dashboard's origin and will fail with a network or 404 error in the browser.

## CSV source

The dashboard reads its CSV URL from a single exported string constant:

- File: /app/ui/src/config.ts
- Exported constant: CSV_URL

Requirements for CSV_URL:

- Replace the shipped placeholder value "TODO".
- Must be an absolute URL with scheme, host, and port pointing at the API origin from /app/api-contract.md.
- Must end at the path /api/user-activity.csv.

While CSV_URL still contains the placeholder or any non-absolute value, the page reports a non-ready status and does not render the table.

## Build artifact

The dashboard is loaded from the static build under /app/ui/dist, not from the TypeScript source. Any change to /app/ui/src/config.ts (or anywhere under /app/ui/src) only affects the live page after the dashboard is rebuilt so that /app/ui/dist contains the new value. The agent is responsible for producing that updated build.

## Visible behavior when wired correctly

When /app/ui/dist is served and the API is running with /app/output/user_activity.csv present:

- The page reports status "ready" via its visible status indicator.
- The page renders one table row per active user.
- Column headers and row values match the exported CSV exactly, including escaped names, unicode names, and empty names.
