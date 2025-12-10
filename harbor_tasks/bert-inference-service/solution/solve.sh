#!/bin/bash
set -e

# --- Part 1: Optimize ---
cat <<'PYTHON' > /app/optimize.py
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from onnxruntime.quantization import quantize_dynamic, QuantType

MODEL_PATH = "/app/model_source"
ONNX_PATH = "/app/model.onnx"
QUANT_PATH = "/app/model.quant.onnx"

def export():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
    model.eval()

    text = "Hello world"
    inputs = tokenizer(text, return_tensors="pt")
    
    torch.onnx.export(
        model,
        (inputs["input_ids"], inputs["attention_mask"]),
        ONNX_PATH,
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch_size", 1: "sequence"},
            "attention_mask": {0: "batch_size", 1: "sequence"},
            "logits": {0: "batch_size"},
        },
        opset_version=12
    )
    print(f"Exported to {ONNX_PATH}")

    quantize_dynamic(
        ONNX_PATH,
        QUANT_PATH,
        weight_type=QuantType.QUInt8
    )
    print(f"Quantized to {QUANT_PATH}")

if __name__ == "__main__":
    export()
PYTHON

python3 /app/optimize.py

# --- Part 2: Server with Priority Batching ---
cat <<'PYTHON' > /app/server.py
"""
BERT Inference Server with Priority-Based Dynamic Batching.

Key features:
1. Priority queue with preemption for high-priority requests
2. Request TTL/deadlines with proper 408 responses
3. Dynamic batching with configurable max size and timeout
"""

import http.server
import socketserver
import json
import threading
import time
import heapq
import onnxruntime as ort
from transformers import AutoTokenizer

# ============ Configuration ============
MODEL_PATH = "/app/model.quant.onnx"
TOKENIZER_PATH = "/app/model_source"

DEFAULT_PRIORITY = 5
DEFAULT_DEADLINE_MS = 500
BATCH_TIMEOUT_SEC = 0.05  # 50ms
MAX_BATCH_SIZE = 16
HIGH_PRIORITY_THRESHOLD = 7

# ============ Global State ============
session = ort.InferenceSession(MODEL_PATH)
tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_PATH)

# Priority queue: (negative_priority, arrival_order, request)
# Using negative priority for max-heap behavior with heapq (min-heap)
priority_queue_lock = threading.Lock()
priority_queue = []
request_counter = 0

# Batching notification
batch_ready = threading.Condition()


# ============ Helper Functions ============

def enqueue_request(request_obj):
    """Add a request to the priority queue."""
    global request_counter

    priority = request_obj.get('priority', DEFAULT_PRIORITY)

    with priority_queue_lock:
        request_counter += 1
        order = request_counter
        # Negative priority for max-heap behavior
        heap_item = (-priority, order, request_obj)
        heapq.heappush(priority_queue, heap_item)

    # Notify batcher that work is available
    with batch_ready:
        batch_ready.notify()


def collect_batch():
    """Collect a batch of requests from the priority queue."""
    batch = []
    start_time = time.time()

    while len(batch) < MAX_BATCH_SIZE:
        elapsed = time.time() - start_time

        # If we have items and timeout reached, return what we have
        if batch and elapsed >= BATCH_TIMEOUT_SEC:
            break

        with priority_queue_lock:
            if not priority_queue:
                # No items available
                if batch:
                    break
                # Wait for items (with timeout)
                remaining = BATCH_TIMEOUT_SEC - elapsed if BATCH_TIMEOUT_SEC > elapsed else 0.01
                time.sleep(min(0.01, remaining))
                continue

            # Check deadline of top item
            neg_priority, order, req = priority_queue[0]
            now_ms = time.time() * 1000
            deadline = req['arrival_time_ms'] + req.get('deadline_ms', DEFAULT_DEADLINE_MS)

            if now_ms > deadline:
                # Request expired - remove and respond with 408
                heapq.heappop(priority_queue)
                req['result_container'].append({'error': 408})
                req['result_event'].set()
                continue

            # Valid request - add to batch
            heapq.heappop(priority_queue)
            batch.append(req)

    return batch


def run_inference(texts):
    """Run ONNX inference on a batch of texts."""
    inputs = tokenizer(texts, return_tensors="np", padding=True, truncation=True)
    ort_inputs = {
        "input_ids": inputs["input_ids"],
        "attention_mask": inputs["attention_mask"]
    }
    outputs = session.run(None, ort_inputs)[0]
    return outputs


def batcher_thread():
    """Background thread that processes batches."""
    while True:
        try:
            # Wait for work if queue is empty
            with batch_ready:
                with priority_queue_lock:
                    empty = len(priority_queue) == 0
                if empty:
                    batch_ready.wait(timeout=1.0)
            
            # Collect batch
            batch = collect_batch()
            if not batch:
                continue
            
            # Double-check deadlines (requests may have expired during collection)
            now_ms = time.time() * 1000
            valid_batch = []
            for req in batch:
                deadline = req['arrival_time_ms'] + req.get('deadline_ms', DEFAULT_DEADLINE_MS)
                if now_ms > deadline:
                    req['result_container'].append({'error': 408})
                    req['result_event'].set()
                else:
                    valid_batch.append(req)
            
            if not valid_batch:
                continue
            
            # Sort by priority (highest first) to maintain ordering semantics
            valid_batch.sort(key=lambda r: -r.get('priority', DEFAULT_PRIORITY))
            
            # Run inference
            texts = [r['text'] for r in valid_batch]
            outputs = run_inference(texts)

            # Distribute results
            for i, req in enumerate(valid_batch):
                logits = outputs[i].tolist()
                req['result_container'].append({'logits': logits})
                req['result_event'].set()
            
        except Exception as e:
            import traceback
            traceback.print_exc()


# Start batcher thread
batcher = threading.Thread(target=batcher_thread, daemon=True)
batcher.start()


# ============ HTTP Handler ============

class InferenceHandler(http.server.BaseHTTPRequestHandler):
    """HTTP handler for inference requests."""
    
    def log_message(self, format, *args):
        pass  # Suppress access logs
    
    def send_json(self, status_code, data):
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def do_POST(self):
        if self.path != "/predict":
            self.send_error(404)
            return

        try:
            # Parse request
            content_length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(content_length))
            
            # Validate required field
            if 'text' not in body:
                self.send_json(400, {"error": "Missing 'text' field"})
                return
            
            # Create request object
            result_container = []
            event = threading.Event()
            request_obj = {
                'text': body['text'],
                'priority': body.get('priority', DEFAULT_PRIORITY),
                'deadline_ms': body.get('deadline_ms', DEFAULT_DEADLINE_MS),
                'arrival_time_ms': time.time() * 1000,
                'result_event': event,
                'result_container': result_container
            }
            
            # Enqueue and wait
            enqueue_request(request_obj)
            
            # Wait for result with generous timeout
            if not event.wait(timeout=30):
                self.send_json(500, {"error": "Request timed out in queue"})
                return
            
            if not result_container:
                self.send_json(500, {"error": "No result produced"})
                return
            
            result = result_container[0]
            
            if 'error' in result:
                error_code = result['error']
                if error_code == 408:
                    self.send_json(408, {"error": "Request Timeout"})
                else:
                    self.send_json(error_code, {"error": str(error_code)})
            else:
                self.send_json(200, result)
                
        except json.JSONDecodeError:
            self.send_json(400, {"error": "Invalid JSON"})
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.send_json(500, {"error": str(e)})


# ============ Main ============


from concurrent.futures import ThreadPoolExecutor

class ThreadPoolTCPServer(socketserver.TCPServer):
    def __init__(self, server_address, RequestHandlerClass, bind_and_activate=True, max_workers=50):
        super().__init__(server_address, RequestHandlerClass, bind_and_activate)
        self.executor = ThreadPoolExecutor(max_workers=max_workers)

    def process_request(self, request, client_address):
        self.executor.submit(self.process_request_thread, request, client_address)

    def process_request_thread(self, request, client_address):
        """Same as in ThreadingMixIn but using thread pool"""
        try:
            self.finish_request(request, client_address)
        except Exception:
            self.handle_error(request, client_address)
        finally:
            self.shutdown_request(request)

if __name__ == "__main__":
    # Use bounded thread pool (50 workers) to prevent OOM under "Thundering Herd"
    server = ThreadPoolTCPServer(("0.0.0.0", 8000), InferenceHandler, max_workers=50)
    server.serve_forever()
PYTHON

echo "Solution files created successfully."
