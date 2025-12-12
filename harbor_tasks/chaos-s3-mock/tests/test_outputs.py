import pytest
import boto3
import requests
import time
import subprocess
import sys
import os
import signal
import json
from botocore.client import Config
from botocore.exceptions import ClientError

ENDPOINT = "http://127.0.0.1:9000"


@pytest.fixture(scope="module", autouse=True)
def server():
    """Start the mock S3 server."""
    # Use start_new_session=True to create a new process group
    # This allows us to kill the entire group (including children/threads)
    proc = subprocess.Popen(
        [sys.executable, "/app/mock_s3.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True
    )
    time.sleep(2)
    yield proc
    
    # Kill the entire process group to ensure no hanging threads/subprocesses
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        pass
    proc.wait()


@pytest.fixture
def s3():
    """Create a boto3 S3 client."""
    return boto3.client(
        's3',
        endpoint_url=ENDPOINT,
        aws_access_key_id='x',
        aws_secret_access_key='x',
        config=Config(signature_version='s3v4', retries={'max_attempts': 0})
    )


def reset_all():
    """Reset all chaos configuration to defaults."""
    requests.post(f"{ENDPOINT}/_control/config", json={
        "consistency_delay": 0.0,
        "error_rate": 0.0,
        "clock_skew_sec": 0.0,
        "bandwidth_limit_bps": 0,
        "latency_ms": 0,
        "latency_jitter_ms": 0
    }, timeout=5)
    requests.delete(f"{ENDPOINT}/_control/partition", timeout=5)
    requests.delete(f"{ENDPOINT}/_control/cascade", timeout=5)
    requests.delete(f"{ENDPOINT}/_control/scenario", timeout=5)
    requests.delete(f"{ENDPOINT}/_control/conditional", timeout=5)
    requests.delete(f"{ENDPOINT}/_control/metrics", timeout=5)


def set_config(**kwargs):
    """Set chaos configuration."""
    resp = requests.post(f"{ENDPOINT}/_control/config", json=kwargs, timeout=5)
    assert resp.status_code == 200


# =============================================================================
# Test 1: Core S3 Operations (CRUD + List + Copy)
# =============================================================================

def test_s3_operations(s3):
    """Verify all core S3 operations work correctly."""
    reset_all()
    bucket = "ops-bucket"
    
    # Create bucket and put object
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="file.txt", Body=b"hello")
    
    # Get object
    resp = s3.get_object(Bucket=bucket, Key="file.txt")
    assert resp["Body"].read() == b"hello"
    
    # Head object
    resp = s3.head_object(Bucket=bucket, Key="file.txt")
    assert resp["ContentLength"] == 5
    
    # List objects
    s3.put_object(Bucket=bucket, Key="folder/nested.txt", Body=b"nested")
    resp = s3.list_objects_v2(Bucket=bucket)
    keys = [obj["Key"] for obj in resp.get("Contents", [])]
    assert "file.txt" in keys
    assert "folder/nested.txt" in keys
    
    # Copy object
    s3.copy_object(Bucket=bucket, Key="copy.txt", CopySource=f"{bucket}/file.txt")
    resp = s3.get_object(Bucket=bucket, Key="copy.txt")
    assert resp["Body"].read() == b"hello"
    
    # Delete object
    s3.delete_object(Bucket=bucket, Key="file.txt")
    with pytest.raises(ClientError) as exc:
        s3.get_object(Bucket=bucket, Key="file.txt")
    assert "NoSuchKey" in str(exc.value)


# =============================================================================
# Test 2: Eventual Consistency
# =============================================================================

def test_eventual_consistency(s3):
    """Verify objects are invisible during consistency delay."""
    reset_all()
    bucket = "consistency-bucket"
    s3.create_bucket(Bucket=bucket)
    
    set_config(consistency_delay=2.0)
    s3.put_object(Bucket=bucket, Key="delayed.txt", Body=b"data")
    
    # Should be invisible
    with pytest.raises(ClientError) as exc:
        s3.get_object(Bucket=bucket, Key="delayed.txt")
    assert "NoSuchKey" in str(exc.value)
    
    # Wait and retry
    time.sleep(2.5)
    resp = s3.get_object(Bucket=bucket, Key="delayed.txt")
    assert resp["Body"].read() == b"data"
    
    reset_all()


# =============================================================================
# Test 3: Fault Injection
# =============================================================================

def test_fault_injection(s3):
    """Verify error rate causes failures or delays."""
    reset_all()
    bucket = "fault-bucket"
    s3.create_bucket(Bucket=bucket)
    
    set_config(error_rate=0.5)
    
    successes = 0
    failures = 0
    for i in range(20):
        try:
            s3.put_object(Bucket=bucket, Key=f"test{i}.txt", Body=b"x")
            successes += 1
        except Exception:
            failures += 1
    
    assert successes > 0, "Expected some successes"
    assert failures > 0, "Expected some failures"
    
    reset_all()


# =============================================================================
# Test 4: Latency Injection
# =============================================================================

def test_latency_injection(s3):
    """Verify latency is added to requests."""
    reset_all()
    bucket = "latency-bucket"
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="test.txt", Body=b"data")
    
    # Baseline
    start = time.time()
    s3.get_object(Bucket=bucket, Key="test.txt")
    baseline = time.time() - start
    
    # With latency
    set_config(latency_ms=500, latency_jitter_ms=50)
    
    start = time.time()
    s3.get_object(Bucket=bucket, Key="test.txt")
    with_latency = time.time() - start
    
    assert with_latency - baseline > 0.4, "Latency not applied"
    
    reset_all()


# =============================================================================
# Test 5: Bandwidth Throttling
# =============================================================================

def test_bandwidth_throttling(s3):
    """Verify download speed is limited."""
    reset_all()
    bucket = "bw-bucket"
    s3.create_bucket(Bucket=bucket)
    
    data = b"x" * 5000  # 5KB
    s3.put_object(Bucket=bucket, Key="large.bin", Body=data)
    
    set_config(bandwidth_limit_bps=1024)  # 1KB/s
    
    start = time.time()
    resp = s3.get_object(Bucket=bucket, Key="large.bin")
    _ = resp["Body"].read()
    elapsed = time.time() - start
    
    # 5KB at 1KB/s should take ~5s (allow 20% tolerance)
    assert elapsed >= 4, f"Too fast: {elapsed}s"
    assert elapsed <= 8, f"Too slow: {elapsed}s"
    
    reset_all()


# =============================================================================
# Test 6: Network Partition
# =============================================================================

def test_network_partition(s3):
    """Verify partitioned keys return 503 with Retry-After."""
    reset_all()
    bucket = "partition-bucket"
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="isolated.txt", Body=b"data")
    
    requests.post(f"{ENDPOINT}/_control/partition", json={
        "isolated_keys": [f"{bucket}/isolated.txt"],
        "isolation_mode": "immediate"
    }, timeout=5)
    
    resp = requests.get(f"{ENDPOINT}/{bucket}/isolated.txt", timeout=5)
    assert resp.status_code == 503
    assert resp.headers.get("Retry-After") == "30"
    
    reset_all()


# =============================================================================
# Test 7: Token Bucket Quota
# =============================================================================

def test_token_bucket_quota(s3):
    """Verify token bucket rate limiting with refill."""
    reset_all()
    bucket = "quota-bucket"
    s3.create_bucket(Bucket=bucket)
    
    requests.post(f"{ENDPOINT}/_control/quota", json={
        "bucket": bucket,
        "requests_per_sec": 2,
        "burst": 2
    }, timeout=5)
    
    # Exhaust tokens
    s3.put_object(Bucket=bucket, Key="1.txt", Body=b"x")
    s3.put_object(Bucket=bucket, Key="2.txt", Body=b"x")
    
    # Should fail
    with pytest.raises(ClientError) as exc:
        s3.put_object(Bucket=bucket, Key="3.txt", Body=b"x")
    assert "429" in str(exc.value) or "TooManyRequests" in str(exc.value)
    
    # Wait for refill
    time.sleep(1.1)
    s3.put_object(Bucket=bucket, Key="4.txt", Body=b"x")  # Should succeed
    
    reset_all()


# =============================================================================
# Test 8: Cascading Failure
# =============================================================================

def test_cascading_failure(s3):
    """Verify cascading failures propagate and expire."""
    reset_all()
    
    s3.create_bucket(Bucket="trigger")
    s3.create_bucket(Bucket="affected")
    s3.put_object(Bucket="trigger", Key="boom", Body=b"x")
    s3.put_object(Bucket="affected", Key="test.txt", Body=b"ok")
    
    requests.post(f"{ENDPOINT}/_control/cascade", json={
        "trigger_key": "trigger/boom",
        "failure_probability": 1.0,
        "affected_buckets": ["affected"],
        "duration_sec": 2,
        "cascade_delay_sec": 0
    }, timeout=5)
    
    # Before trigger - works
    resp = s3.get_object(Bucket="affected", Key="test.txt")
    assert resp["Body"].read() == b"ok"
    
    # Trigger cascade
    s3.head_object(Bucket="trigger", Key="boom")
    
    # Should fail
    with pytest.raises(ClientError):
        s3.get_object(Bucket="affected", Key="test.txt")
    
    # Wait for expiry
    time.sleep(2.5)
    
    # Should work again
    resp = s3.get_object(Bucket="affected", Key="test.txt")
    assert resp["Body"].read() == b"ok"
    
    reset_all()


# =============================================================================
# Test 9: Conditional Failures
# =============================================================================

def test_conditional_failures(s3):
    """Verify conditional rules match patterns and apply actions."""
    reset_all()
    bucket = "cond-bucket"
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="normal.txt", Body=b"ok")
    
    # Block *.log files, delay slow* files
    requests.post(f"{ENDPOINT}/_control/conditional", json={
        "rules": [
            {
                "id": "block-logs",
                "match": {"method": "PUT", "key_pattern": "*.log"},
                "action": "error",
                "error_code": 403,
                "probability": 1.0
            },
            {
                "id": "delay-slow",
                "match": {"key_pattern": "slow*"},
                "action": "delay",
                "delay_ms": 500
            }
        ]
    }, timeout=5)
    
    # Normal file works
    s3.put_object(Bucket=bucket, Key="data.txt", Body=b"ok")
    
    # .log file blocked
    with pytest.raises(ClientError) as exc:
        s3.put_object(Bucket=bucket, Key="app.log", Body=b"log")
    assert exc.value.response['ResponseMetadata']['HTTPStatusCode'] == 403
    
    # slow* file delayed
    s3.put_object(Bucket=bucket, Key="slow.txt", Body=b"x")
    start = time.time()
    s3.get_object(Bucket=bucket, Key="slow.txt")
    assert time.time() - start > 0.4
    
    reset_all()


# =============================================================================
# Test 10: Scenario Playback
# =============================================================================

def test_scenario_playback(s3):
    """Verify timed chaos scenarios execute correctly."""
    reset_all()
    bucket = "scenario-bucket"
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="test.txt", Body=b"data")
    
    requests.post(f"{ENDPOINT}/_control/scenario", json={
        "events": [
            {"offset_sec": 0, "action": "config", "data": {"error_rate": 0.0}},
            {"offset_sec": 1, "action": "config", "data": {"error_rate": 1.0}},
            {"offset_sec": 3, "action": "config", "data": {"error_rate": 0.0}}
        ],
        "loop": False
    }, timeout=5)
    
    # Works at start
    resp = s3.get_object(Bucket=bucket, Key="test.txt")
    assert resp["Body"].read() == b"data"
    
    # Check status - must have 'running' field
    time.sleep(0.5)
    status = requests.get(f"{ENDPOINT}/_control/scenario", timeout=5).json()
    assert "running" in status
    assert status["running"] is True
    
    # Wait for error phase
    time.sleep(1)
    
    try:
        s3.get_object(Bucket=bucket, Key="test.txt")
    except Exception:
        pass  # Expected
    
    # Wait for recovery
    time.sleep(2.5)
    resp = s3.get_object(Bucket=bucket, Key="test.txt")
    assert resp["Body"].read() == b"data"
    
    reset_all()


# =============================================================================
# Test 11: Metrics Tracking
# =============================================================================

def test_metrics_tracking(s3):
    """Verify metrics are tracked correctly."""
    reset_all()
    bucket = "metrics-bucket"
    s3.create_bucket(Bucket=bucket)
    
    s3.put_object(Bucket=bucket, Key="a.txt", Body=b"data")
    s3.get_object(Bucket=bucket, Key="a.txt")
    s3.head_object(Bucket=bucket, Key="a.txt")
    
    metrics = requests.get(f"{ENDPOINT}/_control/metrics", timeout=5).json()
    
    assert metrics["requests_total"] > 0
    assert "PUT" in metrics["requests_by_method"]
    assert "GET" in metrics["requests_by_method"]
    assert metrics["bytes_transferred"] > 0
    
    reset_all()


# =============================================================================
# Test 12: State Export
# =============================================================================

def test_state_export(s3):
    """Verify complete state can be exported."""
    reset_all()
    bucket = "state-bucket"
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="test.txt", Body=b"data")
    
    state = requests.get(f"{ENDPOINT}/_control/state", timeout=5).json()
    
    assert bucket in state["buckets"]
    assert bucket in state["objects"]
    assert "test.txt" in state["objects"][bucket]
    assert "config" in state
    
    reset_all()


# =============================================================================
# Test 13: Clock Skew
# =============================================================================

def test_clock_skew(s3):
    """Verify clock skew affects Date headers and visibility."""
    reset_all()
    bucket = "clock-bucket"
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="test.txt", Body=b"data")
    
    # Get baseline date
    resp1 = requests.get(f"{ENDPOINT}/{bucket}/test.txt", timeout=5)
    date1 = resp1.headers.get("Date", "")
    
    # Set 1 hour ahead
    set_config(clock_skew_sec=3600)
    
    resp2 = requests.get(f"{ENDPOINT}/{bucket}/test.txt", timeout=5)
    date2 = resp2.headers.get("Date", "")
    
    from email.utils import parsedate_to_datetime
    dt1 = parsedate_to_datetime(date1)
    dt2 = parsedate_to_datetime(date2)
    diff = (dt2 - dt1).total_seconds()
    
    assert 3500 < diff < 3700, f"Clock skew not reflected: {diff}s"
    
    reset_all()


# =============================================================================
# Test 14: Fixture Generator Script
# =============================================================================

def test_fixture_generator():
    """Verify fixture generator runs and produces correct output."""
    reset_all()
    
    res = subprocess.run(
        [sys.executable, "/app/generate_fixtures.py"],
        capture_output=True,
        text=True,
        timeout=60
    )
    
    assert res.returncode == 0
    assert "upload" in res.stdout
    assert "success" in res.stdout
    assert "elapsed_ms" in res.stdout
    assert "summary" in res.stdout
    
    # Verify JSON format
    for line in res.stdout.strip().split("\n"):
        data = json.loads(line)
        if data.get("event") == "upload":
            assert "bucket" in data
            assert "key" in data
            assert "elapsed_ms" in data
            break


# =============================================================================
# Test 15: Fixture Edge Cases
# =============================================================================

def test_fixture_edge_cases(s3):
    """Verify fixtures include unicode and nested paths."""
    reset_all()
    
    subprocess.run(
        [sys.executable, "/app/generate_fixtures.py"],
        capture_output=True,
        timeout=60
    )
    
    bucket = "fixtures-bucket"
    resp = s3.list_objects_v2(Bucket=bucket)
    keys = [obj["Key"] for obj in resp.get("Contents", [])]
    
    assert len(keys) >= 50, f"Expected 50+ fixtures, got {len(keys)}"
    # Check for actual unicode characters (emoji, CJK, etc.) in keys
    has_unicode = any(any(ord(c) > 127 for c in k) for k in keys)
    assert has_unicode, "Missing keys with unicode characters (emoji, CJK, etc.)"
    assert any("/" in k for k in keys), "Missing nested paths"
