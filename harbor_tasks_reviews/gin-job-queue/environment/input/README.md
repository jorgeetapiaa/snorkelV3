# Gin Job Queue

A REST API for managing background jobs, built with Go Gin and SQLite.

## Quick Start

```bash
go build -o server ./cmd/server
./server
```

Server runs on port 8080 by default.

## API Endpoints

- `GET /api/health` — Health check
- `GET /api/jobs` — List jobs (supports `?page=&limit=&status=&priority=`)
- `POST /api/jobs` — Create a job
- `GET /api/jobs/:id` — Get a job
- `PUT /api/jobs/:id` — Update a job
- `DELETE /api/jobs/:id` — Delete a job
- `GET /api/jobs/:id/logs` — Get logs for a job
- `GET /api/workers` — List workers
- `POST /api/workers` — Create a worker
- `GET /api/workers/:id` — Get a worker
- `GET /api/stats` — Queue statistics

## Database

SQLite database stored at `data/queue.db`. Migrations are run automatically on startup.
