"""Milestone 2: API endpoints tests."""
import requests


def test_create_job(api):
    """Should create a new job."""
    r = requests.post(f"{api}/api/jobs", json={
        'title': 'Test Job',
        'payload': '{"key": "value"}',
        'priority': 'high'
    })
    assert r.status_code == 201
    data = r.json()
    assert data['title'] == 'Test Job'
    assert data['status'] == 'pending'


def test_get_job(api):
    """Should retrieve job by ID."""
    r = requests.get(f"{api}/api/jobs/1")
    assert r.status_code == 200
    assert r.json()['title'] == 'Process invoices'


def test_update_job(api):
    """Should update job fields."""
    r = requests.put(f"{api}/api/jobs/4", json={
        'priority': 'high'
    })
    assert r.status_code == 200
    assert r.json()['priority'] == 'high'


def test_update_job_status_to_completed(api):
    """Updating status to completed should set completed_at."""
    # Create a job and move it through states
    r = requests.post(f"{api}/api/jobs", json={
        'title': 'Complete me',
        'priority': 'normal'
    })
    job_id = r.json()['id']

    # Start the job
    r = requests.put(f"{api}/api/jobs/{job_id}", json={
        'status': 'running'
    })
    assert r.status_code == 200
    assert r.json()['started_at'] is not None, "started_at should be set when status changes to running"

    # Complete the job
    r = requests.put(f"{api}/api/jobs/{job_id}", json={
        'status': 'completed'
    })
    assert r.status_code == 200
    assert r.json()['completed_at'] is not None, "completed_at should be set when status changes to completed"


def test_delete_job(api):
    """Should delete a job."""
    r = requests.post(f"{api}/api/jobs", json={
        'title': 'Delete Me'
    })
    jid = r.json()['id']

    r = requests.delete(f"{api}/api/jobs/{jid}")
    assert r.status_code == 204

    r = requests.get(f"{api}/api/jobs/{jid}")
    assert r.status_code == 404


def test_pagination_page1_starts_from_beginning(api):
    """Page 1 should return the first N jobs (not skip any)."""
    r = requests.get(f"{api}/api/jobs?page=1&limit=5")
    assert r.status_code == 200
    data = r.json()
    assert data['total'] >= 10, "Expected at least 10 total jobs"
    assert len(data['data']) == 5
    # Page 1 should include the most recent job (highest created_at)
    # With ORDER BY created_at DESC, page 1 should have job 10 (Audit trail)
    titles = [j['title'] for j in data['data']]
    assert 'Audit trail' in titles, \
        f"Page 1 should include the most recent job 'Audit trail', got {titles}"


def test_pagination_page2_different(api):
    """Page 2 should return different results from page 1."""
    r1 = requests.get(f"{api}/api/jobs?page=1&limit=3")
    r2 = requests.get(f"{api}/api/jobs?page=2&limit=3")
    assert r1.status_code == 200
    assert r2.status_code == 200

    data1 = r1.json()
    data2 = r2.json()
    assert len(data1['data']) == 3
    assert len(data2['data']) == 3
    ids1 = {j['id'] for j in data1['data']}
    ids2 = {j['id'] for j in data2['data']}
    assert ids1.isdisjoint(ids2), "Page 1 and 2 should have different jobs"


def test_filter_by_status(api):
    """Should filter jobs by status."""
    r = requests.get(f"{api}/api/jobs?status=pending")
    assert r.status_code == 200
    data = r.json()
    for j in data['data']:
        assert j['status'] == 'pending'


def test_filter_by_priority(api):
    """Should filter jobs by priority."""
    r = requests.get(f"{api}/api/jobs?priority=high")
    assert r.status_code == 200
    data = r.json()
    assert data['total'] >= 3
    for j in data['data']:
        assert j['priority'] == 'high'


def test_missing_title_rejected(api):
    """Should reject jobs without required title."""
    r = requests.post(f"{api}/api/jobs", json={
        'payload': '{"test": true}'
    })
    assert r.status_code == 400
