Milestone 2 — Fix the REST API endpoints so jobs can be created, listed with pagination and filtering, updated through status transitions, and workers can be managed.

Job listings from GET /api/jobs should be ordered by created_at descending (newest first) and support page/limit query parameters. Page 1 must return the first N results with no offset.

When a job's status is updated to "running", the server must automatically set started_at to the current timestamp. When a job's status is updated to "completed", the server must automatically set completed_at to the current timestamp.
