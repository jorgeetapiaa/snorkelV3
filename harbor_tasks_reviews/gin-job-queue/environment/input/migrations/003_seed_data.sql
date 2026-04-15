-- 003_seed_data.sql

INSERT OR IGNORE INTO workers (name, status, capacity) VALUES
    ('worker-alpha', 'active', 10),
    ('worker-beta', 'active', 5),
    ('worker-gamma', 'idle', 8),
    ('worker-delta', 'offline', 3);

INSERT OR IGNORE INTO jobs (title, payload, priority, status, assigned_to, created_at, started_at, completed_at) VALUES
    ('Process invoices', '{"batch": "2024-Q1", "count": 150}', 'high', 'completed', 1, '2024-01-10 08:00:00', '2024-01-10 08:05:00', '2024-01-10 09:00:00'),
    ('Generate report', '{"type": "monthly", "format": "pdf"}', 'normal', 'completed', 1, '2024-01-10 09:00:00', '2024-01-10 09:10:00', '2024-01-10 11:00:00'),
    ('Sync inventory', '{"warehouse": "east", "items": 500}', 'high', 'running', 2, '2024-01-11 10:00:00', '2024-01-11 10:05:00', NULL),
    ('Send notifications', '{"template": "welcome", "recipients": 200}', 'low', 'pending', NULL, '2024-01-12 14:00:00', NULL, NULL),
    ('Backup database', '{"tables": ["users", "orders"], "compress": true}', 'critical', 'completed', 2, '2024-01-13 02:00:00', '2024-01-13 02:01:00', '2024-01-13 02:30:00'),
    ('Resize images', '{"folder": "/uploads", "maxWidth": 1200}', 'normal', 'failed', 1, '2024-01-14 11:00:00', '2024-01-14 11:02:00', NULL),
    ('Import CSV', '{"file": "customers.csv", "delimiter": ","}', 'normal', 'pending', NULL, '2024-01-15 08:00:00', NULL, NULL),
    ('Clean temp files', '{"olderThan": "7d", "path": "/tmp"}', 'low', 'pending', NULL, '2024-01-16 06:00:00', NULL, NULL),
    ('Index search', '{"collection": "products", "fields": ["name", "sku"]}', 'high', 'running', 3, '2024-01-17 09:00:00', '2024-01-17 09:03:00', NULL),
    ('Audit trail', '{"startDate": "2024-01-01", "endDate": "2024-01-31"}', 'normal', 'completed', 1, '2024-01-18 12:00:00', '2024-01-18 12:05:00', '2024-01-18 14:00:00');

INSERT OR IGNORE INTO job_logs (job_id, message, level) VALUES
    (1, 'Job started - processing 150 invoices', 'info'),
    (1, 'Job completed successfully', 'info'),
    (3, 'Syncing inventory for warehouse east', 'info'),
    (5, 'Backup started for 2 tables', 'info'),
    (5, 'Backup completed with compression', 'info'),
    (6, 'Image resize failed: out of memory', 'error');
