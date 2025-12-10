You are an ML Systems Engineer building a production-grade BERT inference service with advanced batching and reliability features.

## Part 1: Model Optimization

Create `/app/optimize.py` that performs the following steps:

1. Load the pretrained BERT-Tiny model from `/app/model_source`.
2. Export it to ONNX format at `/app/model.onnx` with the following configuration:
    - Opset version: 12
    - Input names: `["input_ids", "attention_mask"]` (Exclude `token_type_ids`)
    - Output names: `["logits"]`
    - Dynamic axes:
        - `input_ids`: `{0: "batch_size", 1: "sequence"}`
        - `attention_mask`: `{0: "batch_size", 1: "sequence"}`
        - `logits`: `{0: "batch_size"}`
3. Apply dynamic quantization (Float32 to Int8) and save as `/app/model.quant.onnx`.

The quantized model output must match the original PyTorch model within a tolerance of 0.2 absolute difference per logit.

## Part 2: High-Performance Inference Server

Create `/app/server.py` that serves the quantized ONNX model on port 8000.

### Endpoint Specification

**POST /predict**

Request body:
```json
{
  "text": "input string",
  "priority": 5,
  "deadline_ms": 200
}
```

- `text` (required): The input text to classify.
- `priority` (optional, default 5): Integer 0-9. Higher values are processed first.
- `deadline_ms` (optional, default 500): Maximum milliseconds the request will wait before timing out.

Success response (200):
```json
{"logits": [0.1, -0.5]}
```

Timeout response (408): Return HTTP 408 if the request's deadline expires before processing begins.

## Part 3: Priority-Based Dynamic Batching

Implement a batching system with the following behavior:

1. Incoming requests are placed in a priority queue ordered by priority (highest first), then by arrival time (earliest first for ties).

2. A background worker collects requests into batches:
   - Maximum batch size: 16 requests
   - Maximum wait time: 50ms from when the first request in the current batch arrived

3. Before adding a request to a batch, check if its deadline has expired. If expired, immediately respond with HTTP 408 and do not include it in the batch.

4. Run ONNX inference on the batch and distribute results back to waiting requests.

## Part 4: Priority Preemption

When a high-priority request arrives (priority >= 7), it can preempt the current batch:

1. If a batch is currently being formed (not yet sent to inference), and it contains only low-priority requests (all priorities < 7):
   - Immediately finalize that batch and send it to inference.
   - Start a new batch with the high-priority request.

2. This ensures high-priority requests do not wait behind large accumulations of low-priority work.

## Constraints

- The server must handle concurrent requests without blocking.
- Use only the Python standard library plus the packages pre-installed in the environment: `torch`, `transformers`, `onnxruntime`, `numpy`.
- All server logic must be in `/app/server.py`.
- All optimization logic must be in `/app/optimize.py`.