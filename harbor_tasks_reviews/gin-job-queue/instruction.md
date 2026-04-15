The Go job queue service at /app is broken. It's a REST API built with Gin and SQLite for managing background jobs — clients submit jobs with a JSON payload and priority, workers get registered, and jobs are dispatched to available workers. There's a stats endpoint that should show queue health metrics.

The database layer has schema problems that prevent proper data storage and referential integrity. The job management endpoints have issues with listing, filtering, and status transitions. The stats endpoint returns incorrect queue depth counts, processing time calculations, and worker utilization figures.

Get the service into a working state where the schema is correct, all API endpoints function properly, and the statistics are accurate.

Job listings from GET /api/jobs should be ordered by created_at descending (newest first) and support page/limit query parameters. Page 1 must return the first N results with no offset.

When a job's status is updated to "running", the server must automatically set started_at to the current timestamp. When a job's status is updated to "completed", the server must automatically set completed_at to the current timestamp.

The stats endpoint GET /api/stats must return:

- queue_depth: the number of jobs with status "pending" only (not all jobs).
- avg_processing_hours: the average processing time across completed jobs, calculated as the mean of (completed_at minus started_at) for each completed job, converted to hours.
- worker_utilization: a list of workers with each worker's utilization calculated as (number of assigned jobs / worker capacity) * 100, returned as a float (e.g. 12.5, not 12 or 13).
