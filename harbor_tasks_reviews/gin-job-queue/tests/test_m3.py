"""Milestone 3: Queue statistics tests."""
import requests


def test_stats_endpoint_exists(api):
    """Stats endpoint should respond."""
    r = requests.get(f"{api}/api/stats")
    assert r.status_code == 200


def test_status_counts_present(api):
    """Status counts should include all statuses from seed data."""
    r = requests.get(f"{api}/api/stats")
    data = r.json()
    status_map = {s['status']: s['count'] for s in data['status_counts']}
    assert status_map.get('completed', 0) >= 4
    assert status_map.get('running', 0) >= 2
    assert status_map.get('failed', 0) >= 1


def test_queue_depth_pending_only(api):
    """Queue depth should count only pending jobs, not all jobs.

    The key distinction: queue_depth must be less than total_jobs.
    With seed data: 3 pending out of 10 total.
    """
    r = requests.get(f"{api}/api/stats")
    data = r.json()
    assert data['queue_depth'] < data['total_jobs'], \
        f"Queue depth ({data['queue_depth']}) should be less than total ({data['total_jobs']})"
    assert data['queue_depth'] >= 3, \
        f"Queue depth should be at least 3 (seed pending jobs), got {data['queue_depth']}"


def test_avg_processing_hours(api):
    """Average processing time should be based on completed jobs.

    Completed jobs (completed_at - started_at):
      Job 1: 55 min
      Job 2: 110 min
      Job 5: 29 min
      Job 10: 115 min
    Average = 309/4 min = 1.2875 hours
    """
    r = requests.get(f"{api}/api/stats")
    data = r.json()
    avg = data['avg_processing_hours']
    assert avg != 0, "avg_processing_hours should not be zero"
    assert abs(avg - 1.2875) < 0.5, \
        f"Expected avg ~1.29 hours, got {avg}"


def test_worker_utilization(api):
    """Worker utilization should be properly calculated.

    worker-alpha: 4 jobs / 10 capacity = 40%
    worker-beta: 2 jobs / 5 capacity = 40%
    worker-gamma: 1 job / 8 capacity = 12.5%
    worker-delta: 0 jobs / 3 capacity = 0%
    """
    r = requests.get(f"{api}/api/stats")
    data = r.json()
    util_map = {w['name']: w for w in data['worker_utilization']}

    assert util_map['worker-gamma']['utilization'] == 12.5, \
        f"gamma should be 12.5%, got {util_map['worker-gamma']['utilization']}"
    assert util_map['worker-delta']['utilization'] == 0.0
