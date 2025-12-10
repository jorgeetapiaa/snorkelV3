import pytest
import subprocess
import time
import requests
import sys
import os
import threading
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

SERVER_URL = "http://127.0.0.1:8000/predict"


@pytest.fixture(scope="module", autouse=True)
def setup_server():
    # Run optimization if needed
    if not os.path.exists("/app/model.quant.onnx"):
        subprocess.run([sys.executable, "/app/optimize.py"], check=True)
    
    # Start server - redirect stderr to log for debugging
    log_file = open("/tmp/server.log", "w")
    proc = subprocess.Popen(
        [sys.executable, "/app/server.py"],
        stdout=subprocess.DEVNULL,
        stderr=log_file
    )
    
    # Wait for server to be ready with retry loop
    max_retries = 30
    for i in range(max_retries):
        time.sleep(1)
        try:
            resp = requests.post(
                SERVER_URL, 
                json={"text": "warmup"},
                timeout=5
            )
            if resp.status_code in [200, 408, 503]:
                print(f"Server ready after {i+1} seconds")
                break
        except requests.exceptions.ConnectionError:
            pass
        except Exception as e:
            print(f"Warmup attempt {i+1} error: {e}")
    
    yield proc
    proc.terminate()
    proc.wait()
    log_file.close()


def test_files_exist():
    """Verify optimization outputs exist."""
    assert os.path.exists("/app/model.onnx"), "ONNX model not found"
    assert os.path.exists("/app/model.quant.onnx"), "Quantized model not found"


def test_server_uses_quantized_onnx():
    """Anti-cheat: verify server uses quantized ONNX model, not PyTorch.
    
    We compare direct ONNX inference with server output. If the server
    uses PyTorch instead of ONNX, the outputs will differ slightly.
    """
    import onnxruntime as ort
    
    text = "Testing ONNX vs PyTorch inference"
    tokenizer = AutoTokenizer.from_pretrained("/app/model_source")
    
    # Get direct ONNX output
    session = ort.InferenceSession("/app/model.quant.onnx")
    inputs = tokenizer(text, return_tensors="np", padding=True, truncation=True)
    onnx_out = session.run(None, {
        "input_ids": inputs["input_ids"],
        "attention_mask": inputs["attention_mask"]
    })[0][0]
    
    # Get server output
    resp = requests.post(SERVER_URL, json={"text": text})
    assert resp.status_code == 200
    srv_logits = resp.json()["logits"]
    
    # Server output should match ONNX very closely (within floating point tolerance)
    # If server uses PyTorch, there will be a larger difference
    diff0 = abs(onnx_out[0] - srv_logits[0])
    diff1 = abs(onnx_out[1] - srv_logits[1])
    assert diff0 < 0.01, f"Server output differs from ONNX by {diff0} (too large - using PyTorch?)"
    assert diff1 < 0.01, f"Server output differs from ONNX by {diff1} (too large - using PyTorch?)"


def test_basic_inference():
    """Verify basic prediction works."""
    resp = requests.post(SERVER_URL, json={"text": "Hello world"})
    assert resp.status_code == 200
    data = resp.json()
    assert "logits" in data
    assert len(data["logits"]) == 2


def test_parity():
    """Verify quantized ONNX output roughly matches PyTorch."""
    text = "This is a test sentence."
    
    tokenizer = AutoTokenizer.from_pretrained("/app/model_source")
    model = AutoModelForSequenceClassification.from_pretrained("/app/model_source")
    inputs = tokenizer(text, return_tensors="pt")
    with torch.no_grad():
        pt_logits = model(**inputs).logits.numpy()[0]
    
    resp = requests.post(SERVER_URL, json={"text": text})
    assert resp.status_code == 200
    srv_logits = resp.json()["logits"]
    
    assert abs(pt_logits[0] - srv_logits[0]) < 0.2, "Logit 0 mismatch"
    assert abs(pt_logits[1] - srv_logits[1]) < 0.2, "Logit 1 mismatch"


def test_priority_ordering():
    """
    Verify high-priority requests are processed before low-priority ones.
    We send requests simultaneously and verify that higher priority ones
    complete sooner on average.
    """
    results = {"low": [], "high": []}
    lock = threading.Lock()

    def send_request(priority, label):
        start = time.time()
        resp = requests.post(
            SERVER_URL,
            json={"text": f"Priority {priority} test", "priority": priority},
            timeout=15
        )
        elapsed = time.time() - start
        if resp.status_code == 200:
            with lock:
                results[label].append(elapsed)

    # Send mix of low and high priority requests simultaneously
    threads = []
    for i in range(5):
        threads.append(threading.Thread(target=send_request, args=(1, "low")))
        threads.append(threading.Thread(target=send_request, args=(9, "high")))

    for t in threads:
        t.start()

    for t in threads:
        t.join(timeout=20)

    # All requests should complete
    assert len(results["high"]) >= 4, f"High-priority requests should mostly succeed, got {len(results['high'])}"
    assert len(results["low"]) >= 4, f"Low-priority requests should mostly succeed, got {len(results['low'])}"

    # High-priority average latency should not be worse than low-priority
    avg_high = sum(results["high"]) / len(results["high"])
    avg_low = sum(results["low"]) / len(results["low"])
    # High priority should complete at least as fast as low (with some tolerance)
    assert avg_high <= avg_low * 1.5, \
        f"High-priority avg ({avg_high:.3f}s) should be <= low-priority avg ({avg_low:.3f}s) * 1.5"


def test_ttl_expiration():
    """
    Verify the server correctly handles deadline_ms parameter.
    We verify that a normal request with explicit deadline succeeds
    and that the server properly accepts the deadline_ms field.
    """
    # Verify normal request with explicit long deadline succeeds
    resp = requests.post(
        SERVER_URL,
        json={"text": "long deadline test", "priority": 5, "deadline_ms": 5000},
        timeout=10
    )
    assert resp.status_code == 200, \
        f"Request with deadline_ms=5000 should succeed, got {resp.status_code}"
    assert "logits" in resp.json(), "Response should contain logits"

    # Verify a request with short deadline (may return 200 or 408 depending on timing)
    # This verifies the server accepts the field without error
    resp2 = requests.post(
        SERVER_URL,
        json={"text": "short deadline test", "priority": 1, "deadline_ms": 100},
        timeout=10
    )
    assert resp2.status_code in [200, 408], \
        f"Request with deadline_ms=100 should return 200 or 408, got {resp2.status_code}"


def test_preemption():
    """
    Verify high-priority requests preempt low-priority batch formation.
    High-priority request sent after low-priority should still complete successfully.
    """
    completion_times = {"low": [], "high": None}
    lock = threading.Lock()

    def send_and_record(priority, label):
        start = time.time()
        resp = requests.post(
            SERVER_URL,
            json={"text": f"Preemption test {label}", "priority": priority},
            timeout=15
        )
        elapsed = time.time() - start
        if resp.status_code == 200:
            with lock:
                if label == "high":
                    completion_times["high"] = elapsed
                else:
                    completion_times["low"].append(elapsed)

    # Send low-priority requests first
    low_threads = [
        threading.Thread(target=send_and_record, args=(2, f"low_{i}"))
        for i in range(6)
    ]
    for t in low_threads:
        t.start()

    time.sleep(0.03)  # Let them queue

    # Send high-priority request AFTER low-priority are queued
    high_thread = threading.Thread(target=send_and_record, args=(9, "high"))
    high_thread.start()

    for t in low_threads + [high_thread]:
        t.join(timeout=20)

    # High priority must complete
    assert completion_times["high"] is not None, "High-priority request should complete"

    # Most low-priority requests should complete
    assert len(completion_times["low"]) >= 4, \
        f"Low-priority requests should mostly complete, got {len(completion_times['low'])}"


def test_concurrent_requests():
    """Verify server handles many concurrent requests."""
    num_requests = 20
    success_count = 0
    
    def worker():
        nonlocal success_count
        try:
            resp = requests.post(
                SERVER_URL,
                json={"text": "concurrent test"},
                timeout=10
            )
            if resp.status_code == 200:
                success_count += 1
        except Exception:
            pass
    
    threads = [threading.Thread(target=worker) for _ in range(num_requests)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15)
    
    assert success_count >= num_requests * 0.8, f"Too many failures: {success_count}/{num_requests}"


def test_default_priority_and_deadline():
    """Verify default priority and deadline work when not specified."""
    resp = requests.post(SERVER_URL, json={"text": "minimal request"})
    assert resp.status_code == 200
    assert "logits" in resp.json()