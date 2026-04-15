Milestone 3 — Fix the stats endpoint so it returns accurate queue depth, average processing time for completed jobs, and correct worker utilization percentages.

The stats endpoint GET /api/stats must return:

- queue_depth: the number of jobs with status "pending" only (not all jobs).
- avg_processing_hours: the average processing time across completed jobs, calculated as the mean of (completed_at minus started_at) for each completed job, converted to hours.
- worker_utilization: a list of workers with each worker's utilization calculated as (number of assigned jobs / worker capacity) * 100, returned as a float (e.g. 12.5, not 12 or 13).
