"""Milestone 1: Database schema tests."""
import requests


def test_server_healthy(api):
    """Server should start without crashing."""
    r = requests.get(f"{api}/api/health")
    assert r.status_code == 200


def test_jobs_exist(api):
    """Jobs table should exist with seed data."""
    r = requests.get(f"{api}/api/jobs")
    assert r.status_code == 200
    data = r.json()
    assert data['total'] == 10, f"Expected 10 seed jobs, got {data['total']}"


def test_workers_seeded(api):
    """Workers should be seeded."""
    r = requests.get(f"{api}/api/workers")
    assert r.status_code == 200
    workers = r.json()['data']
    assert len(workers) == 4, f"Expected 4 workers, got {len(workers)}"


def test_job_logs_accessible(api):
    """Logs for job 1 should be retrievable."""
    r = requests.get(f"{api}/api/jobs/1/logs")
    assert r.status_code == 200
    logs = r.json()['data']
    assert len(logs) == 2, f"Expected 2 logs for job 1, got {len(logs)}"


def test_seed_job_has_payload(api):
    """Seed job 1 should have a JSON payload as string."""
    r = requests.get(f"{api}/api/jobs/1")
    assert r.status_code == 200
    data = r.json()
    payload = data.get('payload')
    assert payload is not None, "Payload should not be null"
    assert isinstance(payload, str), \
        f"Payload should be a string, got {type(payload)}"


def test_foreign_key_integrity(api):
    """Creating a log for non-existent job should fail when FK enforced."""
    r = requests.post(f"{api}/api/logs", json={
        'job_id': 99999,
        'message': 'This should fail',
        'level': 'info'
    })
    assert r.status_code == 500, \
        f"Expected FK violation (500), got {r.status_code}"
