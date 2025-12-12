# Chaos S3 Mock Server

Build a **Chaos S3 Mock Server** in Python that simulates distributed storage failures.

## File Requirements

Create these files at the exact paths specified:

- `/app/mock_s3.py` - The HTTP server (listens on `0.0.0.0:9000`)
- `/app/generate_fixtures.py` - Fixture generator script

---

## HTTP Server Implementation

Use Python's `http.server` module with threading support:

```python
import http.server
import socketserver
import json
import time
import threading
from urllib.parse import unquote

PORT = 9000

class S3Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    
    def log_message(self, *args):
        pass  # Suppress logging
    
    def send_xml(self, xml, status=200):
        data = xml.encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/xml")
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)
    
    def send_json(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)
    
    def get_bucket_key(self):
        path = unquote(self.path.split("?")[0].strip("/"))
        parts = path.split("/", 1)
        return parts[0] if parts else "", parts[1] if len(parts) > 1 else ""
    
    def do_GET(self):
        bucket, key = self.get_bucket_key()
        # Handle requests...
    
    def do_PUT(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        bucket, key = self.get_bucket_key()
        # Handle requests...
    
    def do_DELETE(self):
        bucket, key = self.get_bucket_key()
        # Handle requests...
    
    def do_HEAD(self):
        bucket, key = self.get_bucket_key()
        # Handle requests...
    
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        data = json.loads(body) if body else {}
        # Handle control API...

class ThreadedServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

if __name__ == "__main__":
    print(f"Chaos S3 listening on {PORT}")
    ThreadedServer(("0.0.0.0", PORT), S3Handler).serve_forever()
```

---

## Core S3 API

Implement these operations:

| Operation | Method | Path | Notes |
|-----------|--------|------|-------|
| Create Bucket | PUT | `/bucket` | Returns 200 |
| Put Object | PUT | `/bucket/key` | Store object with metadata |
| Get Object | GET | `/bucket/key` | Return object data |
| List Objects V2 | GET | `/bucket?list-type=2` | Return XML listing |
| Delete Object | DELETE | `/bucket/key` | Remove object |
| Head Object | HEAD | `/bucket/key` | Return metadata only |
| Copy Object | PUT | `/bucket/key` with `x-amz-copy-source` header | Server-side copy. The `x-amz-copy-source` header value is `bucket/key` (the source object path). Copy preserves original object data and metadata. |

**XML Response Format** (for boto3 compatibility):

```xml
<?xml version="1.0"?>
<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <Name>bucket</Name>
  <MaxKeys>1000</MaxKeys>
  <IsTruncated>false</IsTruncated>
  <KeyCount>2</KeyCount>
  <Contents>
    <Key>example-object</Key>
    <Size>123</Size>
    <LastModified>2024-01-01T00:00:00.000Z</LastModified>
  </Contents>
</ListBucketResult>
```

*Note: Repeat the `<Contents>` block for each object in the bucket.*

*XML Escaping: Object keys must be properly XML-escaped in responses (e.g., `&` → `&amp;`, `<` → `&lt;`, `>` → `&gt;`). Unicode characters should be preserved as-is.*

**Error Response Format**:

```xml
<Error><Code>NoSuchKey</Code><Message>Key not found</Message></Error>
```

---

## Chaos Control API

### 1. Basic Configuration

**Endpoint:** `POST /_control/config`

```json
{
  "consistency_delay": 2.0,
  "error_rate": 0.25,
  "clock_skew_sec": -5.0,
  "bandwidth_limit_bps": 10240,
  "latency_ms": 100,
  "latency_jitter_ms": 50
}
```

| Field | Effect |
|-------|--------|
| `consistency_delay` | Objects invisible for N seconds after write (GET returns 404) |
| `error_rate` | 0.0-1.0, percentage of requests that fail (50% return 500, 50% delay 2s) |
| `clock_skew_sec` | Offset in seconds for Date headers in responses. Server must include a `Date` HTTP header in all responses reflecting the configured offset (current time + skew seconds). |
| `bandwidth_limit_bps` | Limit download speed in bytes per second |
| `latency_ms` | Base latency added to every request |
| `latency_jitter_ms` | Random ± jitter added to latency |

Control API endpoints (`/_control/*`) are exempt from fault injection.

---

### 2. Network Partition

**Create:** `POST /_control/partition`

```json
{
  "isolated_keys": ["bucket/key1", "bucket/key2"],
  "isolation_mode": "immediate"
}
```

When `isolation_mode` is `"immediate"`, return `503 Service Unavailable` with `Retry-After: 30` header immediately.

**Clear:** `DELETE /_control/partition`

---

### 3. Token Bucket Quota

**Set:** `POST /_control/quota`

```json
{
  "bucket": "my-bucket",
  "requests_per_sec": 10,
  "burst": 5
}
```

- Tokens regenerate continuously at `requests_per_sec` rate
- Max tokens = `burst`
- Each request consumes 1 token
- When tokens < 1, return `429 Too Many Requests`
- After waiting, tokens refill and requests succeed again

---

### 4. Cascading Failure

**Configure:** `POST /_control/cascade`

```json
{
  "trigger_key": "bucket/critical-key",
  "failure_probability": 0.8,
  "affected_buckets": ["bucket1", "bucket2"],
  "duration_sec": 60,
  "cascade_delay_sec": 0
}
```

When `trigger_key` is accessed (GET or HEAD):
1. Mark `affected_buckets` as degraded for `duration_sec`
2. Degraded buckets have `failure_probability` chance of returning 500
3. After duration expires, buckets return to normal

**Clear:** `DELETE /_control/cascade`

---

### 5. Chaos Scenario Playback

**Start:** `POST /_control/scenario`

```json
{
  "events": [
    {"offset_sec": 0, "action": "config", "data": {"error_rate": 0.0}},
    {"offset_sec": 5, "action": "config", "data": {"error_rate": 0.5}},
    {"offset_sec": 15, "action": "config", "data": {"error_rate": 0.0}}
  ],
  "loop": false
}
```

Events execute at their `offset_sec` after scenario start. The `config` action applies configuration changes.

**Stop:** `DELETE /_control/scenario`

**Get Status:** `GET /_control/scenario` - Returns JSON:
```json
{
  "running": true,
  "elapsed_sec": 12.5
}
```

---

### 6. Conditional Failures

**Configure:** `POST /_control/conditional`

```json
{
  "rules": [
    {
      "id": "block-logs",
      "match": {"method": "PUT", "key_pattern": "*.log"},
      "action": "error",
      "error_code": 403,
      "probability": 1.0
    },
    {
      "id": "slow-downloads",
      "match": {"key_pattern": "slow*"},
      "action": "delay",
      "delay_ms": 500
    }
  ]
}
```

Match conditions:
- `method`: HTTP method (GET, PUT, HEAD, DELETE)
- `key_pattern`: glob pattern for object key (`*` and `?` wildcards)

Actions:
- `error`: return specified `error_code`
- `delay`: add `delay_ms` before processing

Rules are evaluated in order; first matching rule wins.

**Clear:** `DELETE /_control/conditional`

---

### 7. Metrics & State

**Get Metrics:** `GET /_control/metrics`

```json
{
  "requests_total": 1234,
  "requests_by_method": {"GET": 500, "PUT": 400},
  "requests_by_bucket": {"bucket1": 300},
  "errors_injected": 45,
  "bytes_transferred": 1048576
}
```

**Reset:** `DELETE /_control/metrics`

**Export State:** `GET /_control/state` - Returns JSON with:
- `buckets`: list of bucket names
- `objects`: dict mapping bucket → keys → metadata
- `config`: current chaos configuration

---

## Fixture Generator

Create `/app/generate_fixtures.py` that:

1. Creates bucket `fixtures-bucket`
2. Uploads 100 objects with edge-case S3 keys:
   - Unicode keys containing emoji and CJK characters
   - Keys with spaces and whitespace
   - Keys with special symbols
   - Nested keys with multiple slash separators
   - Long keys with 100+ characters

3. Outputs JSON logs to stdout:
```json
{"event": "upload", "bucket": "fixtures-bucket", "key": "...", "size": 123, "status": "success", "elapsed_ms": 45}
```

4. Reports summary at end:
```json
{"event": "summary", "total": 100, "success": 98, "failed": 2}
```

---

## Implementation Notes

- Use Python standard library only (`http.server`, `socketserver`, `json`, `time`, `threading`)
- Server must be multi-threaded (use `ThreadingMixIn`)
- All state is in-memory (dict structures)
- `boto3` is pre-installed for fixture generator
- Server must respond within 5 seconds of script start
- Accept any AWS signature (mock validation)
