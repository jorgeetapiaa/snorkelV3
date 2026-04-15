The Go job queue service at /app is broken. It's a REST API built with Gin and SQLite for managing background jobs — clients submit jobs with a JSON payload and priority, workers get registered, and jobs are dispatched to available workers. There's a stats endpoint that should show queue health metrics.

The database layer has schema problems that prevent proper data storage and referential integrity. The job management endpoints have issues with listing, filtering, and status transitions. The stats endpoint returns incorrect queue depth counts, processing time calculations, and worker utilization figures.

Get the service into a working state where the schema is correct, all API endpoints function properly, and the statistics are accurate.

Milestone 1 — Fix the database schema so all tables are created with correct constraints, foreign keys are enforced, and seed data loads properly.
