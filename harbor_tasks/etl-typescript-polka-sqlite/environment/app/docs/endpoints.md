# HTTP endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | /health | Readiness probe returning { "status": "ok" }. |
| GET | /api/activities?page=N | Paginated user activity payload for the ETL. |
| GET | /api/user-activity.csv | The exported CSV at /app/output/user_activity.csv served as text/csv with CORS enabled, for the React dashboard to consume. Returns 404 until the exporter has produced the file. |
| GET | /api/__stats | Request counters for tests (not part of the agent spec). |
