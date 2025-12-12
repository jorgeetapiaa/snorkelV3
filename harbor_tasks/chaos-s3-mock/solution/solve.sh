#!/bin/bash
set -e

# Create the mock S3 server
cat <<'PYTHON' > /app/mock_s3.py
import http.server
import socketserver
import json
import time
import random
import threading
import math
import fnmatch
from urllib.parse import unquote, parse_qs
from datetime import datetime, timezone

PORT = 9000

# Storage
DATA_STORE = {}
BUCKETS = set()

# Configuration
CONFIG = {
    "consistency_delay": 0.0,
    "error_rate": 0.0,
    "clock_skew_sec": 0.0,
    "bandwidth_limit_bps": 0,
    "latency_ms": 0,
    "latency_jitter_ms": 0
}

# State
PARTITIONS = {}
QUOTAS = {}
CASCADES = {}
DEGRADED = {}
CONDITIONAL_RULES = []
METRICS = {
    "requests_total": 0,
    "requests_by_method": {},
    "requests_by_bucket": {},
    "errors_injected": 0,
    "bytes_transferred": 0,
    "quota_exhaustions": 0
}

SCENARIO_THREAD = None
SCENARIO_STOP = threading.Event()
SCENARIO_START_TIME = None
SCENARIO_CONFIG = None
LOCK = threading.RLock()


def get_skewed_time():
    return time.time() + CONFIG["clock_skew_sec"]


def format_date(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")


def format_iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def check_quota(bucket):
    with LOCK:
        if bucket not in QUOTAS:
            return True, 0
        q = QUOTAS[bucket]
        now = time.time()
        q["tokens"] = min(q["burst"], q["tokens"] + (now - q["last_update"]) * q["rate"])
        q["last_update"] = now
        if q["tokens"] >= 1:
            q["tokens"] -= 1
            return True, 0
        return False, math.ceil((1 - q["tokens"]) / q["rate"])


def check_degraded(bucket):
    with LOCK:
        if bucket in DEGRADED and time.time() < DEGRADED[bucket]["until"]:
            if random.random() < DEGRADED[bucket]["probability"]:
                return True
        elif bucket in DEGRADED:
            del DEGRADED[bucket]
    return False


def trigger_cascade(key):
    with LOCK:
        if key not in CASCADES:
            return
        c = CASCADES[key]
        delay = c.get("cascade_delay_sec", 0)
        
        def apply():
            if delay > 0:
                time.sleep(delay)
            with LOCK:
                until = time.time() + c["duration_sec"]
                for b in c["affected_buckets"]:
                    if b in DEGRADED:
                        DEGRADED[b]["until"] = max(DEGRADED[b]["until"], until)
                    else:
                        DEGRADED[b] = {"until": until, "probability": c["failure_probability"]}
        
        threading.Thread(target=apply, daemon=True).start()


def check_conditional(method, bucket, key, headers, size=0):
    with LOCK:
        for rule in CONDITIONAL_RULES:
            m = rule.get("match", {})
            if "method" in m and m["method"] != method:
                continue
            if "key_pattern" in m and not fnmatch.fnmatch(key, m["key_pattern"]):
                continue
            if "bucket_pattern" in m and not fnmatch.fnmatch(bucket, m["bucket_pattern"]):
                continue
            if "size_gt" in m and size <= m["size_gt"]:
                continue
            if "size_lt" in m and size >= m["size_lt"]:
                continue
            if "header" in m:
                hval = headers.get(m["header"].lower(), "")
                if not hval or ("header_value" in m and hval != m["header_value"]):
                    continue
            if random.random() > rule.get("probability", 1.0):
                continue
            return rule.get("action"), rule
    return None, None


def run_scenario(events, loop=False):
    global SCENARIO_START_TIME
    SCENARIO_START_TIME = time.time()
    while True:
        start = time.time()
        for e in sorted(events, key=lambda x: x["offset_sec"]):
            if SCENARIO_STOP.is_set():
                return
            wait = e["offset_sec"] - (time.time() - start)
            if wait > 0 and SCENARIO_STOP.wait(wait):
                return
            with LOCK:
                action, data = e["action"], e.get("data", {})
                if action == "config":
                    CONFIG.update(data)
                elif action == "partition":
                    for k in data.get("isolated_keys", []):
                        PARTITIONS[k] = data.get("isolation_mode", "immediate")
                elif action == "clear_partition":
                    PARTITIONS.clear()
                elif action == "quota" and data.get("bucket"):
                    QUOTAS[data["bucket"]] = {"tokens": data.get("burst", 5), "last_update": time.time(),
                                               "rate": data.get("requests_per_sec", 10), "burst": data.get("burst", 5)}
                elif action == "cascade" and data.get("trigger_key"):
                    CASCADES[data["trigger_key"]] = {
                        "affected_buckets": data.get("affected_buckets", []),
                        "failure_probability": data.get("failure_probability", 0.5),
                        "duration_sec": data.get("duration_sec", 60),
                        "cascade_delay_sec": data.get("cascade_delay_sec", 0)
                    }
        if not loop:
            break


class S3Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def date_time_string(self, ts=None):
        return format_date(get_skewed_time())

    def send_xml(self, xml, status=200):
        data = xml.encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/xml")
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, obj, status=200):
        data = json.dumps(obj, indent=2).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def send_error_xml(self, code, err, msg, hdrs=None):
        xml = f"<Error><Code>{err}</Code><Message>{msg}</Message></Error>".encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/xml")
        self.send_header("Content-Length", len(xml))
        for k, v in (hdrs or {}).items():
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(xml)

    def get_bucket_key(self):
        path = unquote(self.path.split("?")[0].strip("/"))
        parts = path.split("/", 1)
        return parts[0] if parts else "", parts[1] if len(parts) > 1 else ""

    def apply_latency(self):
        d = CONFIG["latency_ms"] + random.uniform(-CONFIG["latency_jitter_ms"], CONFIG["latency_jitter_ms"])
        if d > 0:
            time.sleep(d / 1000)

    def record(self, method, bucket):
        with LOCK:
            METRICS["requests_total"] += 1
            METRICS["requests_by_method"][method] = METRICS["requests_by_method"].get(method, 0) + 1
            if bucket:
                METRICS["requests_by_bucket"][bucket] = METRICS["requests_by_bucket"].get(bucket, 0) + 1

    def check_partition(self, bucket, key):
        k = f"{bucket}/{key}" if key else bucket
        if k in PARTITIONS:
            mode = PARTITIONS[k]
            if mode == "blackhole":
                while True:
                    time.sleep(60)
            elif mode == "timeout":
                time.sleep(30)
            self.send_error_xml(503, "ServiceUnavailable", "Partition", {"Retry-After": "30"})
            return True
        return False

    def check_faults(self):
        if self.path.startswith("/_control"):
            return False
        if random.random() < CONFIG["error_rate"]:
            with LOCK:
                METRICS["errors_injected"] += 1
            if random.random() < 0.5:
                time.sleep(2)
                return False
            self.send_error_xml(500, "InternalError", "Chaos")
            return True
        return False

    def do_POST(self):
        global SCENARIO_THREAD, SCENARIO_STOP, SCENARIO_CONFIG
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        data = json.loads(body) if body else {}

        def ok():
            self.send_response(200)
            self.send_header("Content-Length", 2)
            self.end_headers()
            self.wfile.write(b"OK")

        if self.path == "/_control/config":
            with LOCK:
                CONFIG.update(data)
            return ok()
        if self.path == "/_control/partition":
            with LOCK:
                for k in data.get("isolated_keys", []):
                    PARTITIONS[k] = data.get("isolation_mode", "immediate")
            return ok()
        if self.path == "/_control/quota":
            if b := data.get("bucket"):
                with LOCK:
                    QUOTAS[b] = {"tokens": data.get("burst", 5), "last_update": time.time(),
                                 "rate": data.get("requests_per_sec", 10), "burst": data.get("burst", 5)}
            return ok()
        if self.path == "/_control/cascade":
            if t := data.get("trigger_key"):
                with LOCK:
                    CASCADES[t] = {"affected_buckets": data.get("affected_buckets", []),
                                   "failure_probability": data.get("failure_probability", 0.5),
                                   "duration_sec": data.get("duration_sec", 60),
                                   "cascade_delay_sec": data.get("cascade_delay_sec", 0)}
            return ok()
        if self.path == "/_control/scenario":
            if SCENARIO_THREAD and SCENARIO_THREAD.is_alive():
                SCENARIO_STOP.set()
                SCENARIO_THREAD.join(1)
            SCENARIO_STOP = threading.Event()
            SCENARIO_CONFIG = data
            SCENARIO_THREAD = threading.Thread(target=run_scenario, args=(data.get("events", []), data.get("loop", False)), daemon=True)
            SCENARIO_THREAD.start()
            return ok()
        if self.path == "/_control/conditional":
            with LOCK:
                CONDITIONAL_RULES.clear()
                CONDITIONAL_RULES.extend(data.get("rules", []))
            return ok()
        self.send_error(404)

    def do_DELETE(self):
        global SCENARIO_STOP

        def ok():
            self.send_response(200)
            self.send_header("Content-Length", 2)
            self.end_headers()
            self.wfile.write(b"OK")

        if self.path == "/_control/partition":
            with LOCK:
                PARTITIONS.clear()
            return ok()
        if self.path.startswith("/_control/partition/"):
            with LOCK:
                PARTITIONS.pop(self.path[20:], None)
            return ok()
        if self.path.startswith("/_control/quota/"):
            with LOCK:
                QUOTAS.pop(self.path[16:], None)
            return ok()
        if self.path == "/_control/cascade":
            with LOCK:
                CASCADES.clear()
                DEGRADED.clear()
            return ok()
        if self.path == "/_control/scenario":
            SCENARIO_STOP.set()
            return ok()
        if self.path == "/_control/conditional":
            with LOCK:
                CONDITIONAL_RULES.clear()
            return ok()
        if self.path.startswith("/_control/conditional/"):
            with LOCK:
                CONDITIONAL_RULES[:] = [r for r in CONDITIONAL_RULES if r.get("id") != self.path[22:]]
            return ok()
        if self.path == "/_control/metrics":
            with LOCK:
                METRICS.update({"requests_total": 0, "requests_by_method": {}, "requests_by_bucket": {},
                               "errors_injected": 0, "bytes_transferred": 0, "quota_exhaustions": 0})
            return ok()

        bucket, key = self.get_bucket_key()
        self.record("DELETE", bucket)
        self.apply_latency()
        if not key:
            return self.send_error_xml(400, "BadRequest", "Key required")
        if self.check_partition(bucket, key) or self.check_faults():
            return
        allowed, wait = check_quota(bucket)
        if not allowed:
            with LOCK:
                METRICS["quota_exhaustions"] += 1
            return self.send_error_xml(429, "TooManyRequests", "Rate limit", {"Retry-After": str(wait)})
        action, _ = check_conditional("DELETE", bucket, key, {k.lower(): v for k, v in self.headers.items()})
        if action == "error":
            return self.send_error_xml(403, "ConditionalError", "Blocked")

        with LOCK:
            if bucket in DATA_STORE:
                DATA_STORE[bucket].pop(key, None)
        self.send_response(204)
        self.send_header("Content-Length", 0)
        self.end_headers()

    def do_PUT(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        bucket, key = self.get_bucket_key()
        self.record("PUT", bucket)
        self.apply_latency()

        if self.check_faults() or self.check_partition(bucket, key):
            return
        allowed, wait = check_quota(bucket)
        if not allowed:
            with LOCK:
                METRICS["quota_exhaustions"] += 1
            return self.send_error_xml(429, "TooManyRequests", "Rate limit", {"Retry-After": str(wait)})

        # Copy operation
        if src := self.headers.get("x-amz-copy-source"):
            src = unquote(src.lstrip("/"))
            parts = src.split("/", 1)
            if len(parts) != 2:
                return self.send_error_xml(400, "BadRequest", "Invalid source")
            with LOCK:
                if parts[0] not in DATA_STORE or parts[1] not in DATA_STORE[parts[0]]:
                    return self.send_error_xml(404, "NoSuchKey", "Source not found")
                m = DATA_STORE[parts[0]][parts[1]]
                if get_skewed_time() < m["visible_at"]:
                    return self.send_error_xml(404, "NoSuchKey", "Source not visible")
                if bucket not in BUCKETS:
                    BUCKETS.add(bucket)
                    DATA_STORE[bucket] = {}
                DATA_STORE[bucket][key] = {"data": m["data"], "visible_at": time.time() + CONFIG["consistency_delay"],
                                            "last_modified": time.time() + CONFIG["clock_skew_sec"], "size": m["size"]}
            return self.send_xml(f'<?xml version="1.0"?><CopyObjectResult><LastModified>{format_iso(time.time())}</LastModified><ETag>"{hash(m["data"]) & 0xFFFFFFFF:08x}"</ETag></CopyObjectResult>')

        if check_degraded(bucket):
            return self.send_error_xml(500, "InternalError", "Degraded")
        action, rule = check_conditional("PUT", bucket, key, {k.lower(): v for k, v in self.headers.items()}, length)
        if action == "error":
            return self.send_error_xml(rule.get("error_code", 403), "ConditionalError", "Blocked")
        if action == "delay":
            time.sleep(rule.get("delay_ms", 0) / 1000)

        # Create bucket
        if not key:
            with LOCK:
                BUCKETS.add(bucket)
                if bucket not in DATA_STORE:
                    DATA_STORE[bucket] = {}
            self.send_response(200)
            self.send_header("Content-Length", 0)
            self.end_headers()
            return

        if bucket not in BUCKETS:
            return self.send_error_xml(404, "NoSuchBucket", "Bucket not found")

        with LOCK:
            if bucket not in DATA_STORE:
                DATA_STORE[bucket] = {}
            DATA_STORE[bucket][key] = {"data": body, "visible_at": time.time() + CONFIG["consistency_delay"],
                                        "last_modified": time.time() + CONFIG["clock_skew_sec"], "size": length}
            METRICS["bytes_transferred"] += length
        self.send_response(200)
        self.send_header("Content-Length", 0)
        self.send_header("ETag", f'"{hash(body) & 0xFFFFFFFF:08x}"')
        self.end_headers()

    def do_HEAD(self):
        bucket, key = self.get_bucket_key()
        self.record("HEAD", bucket)
        self.apply_latency()
        if self.check_faults() or self.check_partition(bucket, key):
            return
        allowed, wait = check_quota(bucket)
        if not allowed:
            return self.send_error_xml(429, "TooManyRequests", "Rate limit", {"Retry-After": str(wait)})
        if check_degraded(bucket):
            return self.send_error_xml(500, "InternalError", "Degraded")
        if key:
            trigger_cascade(f"{bucket}/{key}")
        if bucket not in BUCKETS:
            return self.send_error_xml(404, "NoSuchBucket", "Not found")
        if not key:
            self.send_response(200)
            self.send_header("Content-Length", 0)
            self.end_headers()
            return
        with LOCK:
            if bucket in DATA_STORE and key in DATA_STORE[bucket]:
                m = DATA_STORE[bucket][key]
                if get_skewed_time() >= m["visible_at"]:
                    self.send_response(200)
                    self.send_header("Content-Length", m["size"])
                    self.send_header("Last-Modified", format_date(m["last_modified"]))
                    self.end_headers()
                    return
        self.send_error_xml(404, "NoSuchKey", "Not found")

    def do_GET(self):
        if self.path == "/_control/metrics":
            with LOCK:
                return self.send_json({"requests_total": METRICS["requests_total"],
                                       "requests_by_method": METRICS["requests_by_method"],
                                       "requests_by_bucket": METRICS["requests_by_bucket"],
                                       "errors_injected": METRICS["errors_injected"],
                                       "bytes_transferred": METRICS["bytes_transferred"],
                                       "active_partitions": list(PARTITIONS.keys()),
                                       "degraded_buckets": list(DEGRADED.keys()),
                                       "quota_exhaustions": METRICS["quota_exhaustions"],
                                       "current_config": CONFIG.copy()})
        if self.path == "/_control/state":
            with LOCK:
                state = {"buckets": list(BUCKETS), "objects": {}, "config": CONFIG.copy(),
                         "partitions": dict(PARTITIONS), "quotas": {k: {"rate": v["rate"], "burst": v["burst"]} for k, v in QUOTAS.items()}}
                for b, keys in DATA_STORE.items():
                    state["objects"][b] = {k: {"size": m["size"]} for k, m in keys.items()}
                return self.send_json(state)
        if self.path == "/_control/scenario":
            with LOCK:
                return self.send_json({"running": SCENARIO_THREAD is not None and SCENARIO_THREAD.is_alive(),
                                       "elapsed_sec": time.time() - SCENARIO_START_TIME if SCENARIO_START_TIME else 0})

        bucket, key = self.get_bucket_key()
        self.record("GET", bucket)
        self.apply_latency()
        if self.check_faults() or self.check_partition(bucket, key):
            return
        allowed, wait = check_quota(bucket)
        if not allowed:
            return self.send_error_xml(429, "TooManyRequests", "Rate limit", {"Retry-After": str(wait)})
        if check_degraded(bucket):
            return self.send_error_xml(500, "InternalError", "Degraded")
        if key:
            trigger_cascade(f"{bucket}/{key}")
        if bucket not in BUCKETS:
            return self.send_error_xml(404, "NoSuchBucket", "Not found")

        # List objects
        if not key:
            now = get_skewed_time()
            xml = f'<?xml version="1.0"?><ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><Name>{bucket}</Name><MaxKeys>1000</MaxKeys><IsTruncated>false</IsTruncated>'
            count = 0
            with LOCK:
                for k, m in DATA_STORE.get(bucket, {}).items():
                    if now >= m["visible_at"]:
                        ek = k.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                        xml += f'<Contents><Key>{ek}</Key><Size>{m["size"]}</Size><LastModified>{format_iso(m["last_modified"])}</LastModified></Contents>'
                        count += 1
            xml += f'<KeyCount>{count}</KeyCount></ListBucketResult>'
            return self.send_xml(xml)

        # Get object
        with LOCK:
            size = DATA_STORE.get(bucket, {}).get(key, {}).get("size", 0)
        bw = None
        action, rule = check_conditional("GET", bucket, key, {k.lower(): v for k, v in self.headers.items()}, size)
        if action == "error":
            return self.send_error_xml(rule.get("error_code", 403), "ConditionalError", "Blocked")
        if action == "delay":
            time.sleep(rule.get("delay_ms", 0) / 1000)
        if action == "throttle":
            bw = rule.get("bandwidth_bps", 1024)

        with LOCK:
            if bucket in DATA_STORE and key in DATA_STORE[bucket]:
                m = DATA_STORE[bucket][key]
                if get_skewed_time() >= m["visible_at"]:
                    data = m["data"]
                    bw = bw or CONFIG["bandwidth_limit_bps"]
                    self.send_response(200)
                    if bw > 0:
                        self.send_header("Transfer-Encoding", "chunked")
                    else:
                        self.send_header("Content-Length", len(data))
                    self.send_header("Last-Modified", format_date(m["last_modified"]))
                    self.send_header("Content-Type", "application/octet-stream")
                    self.end_headers()
                    if bw > 0:
                        chunk = max(1, bw // 10)
                        start = time.time()
                        for i in range(0, len(data), chunk):
                            c = data[i:i+chunk]
                            self.wfile.write(f"{len(c):x}\r\n".encode() + c + b"\r\n")
                            self.wfile.flush()
                            METRICS["bytes_transferred"] += len(c)
                            expected = (i + len(c)) / bw
                            sleep = expected - (time.time() - start)
                            if sleep > 0:
                                time.sleep(sleep)
                        self.wfile.write(b"0\r\n\r\n")
                    else:
                        self.wfile.write(data)
                        METRICS["bytes_transferred"] += len(data)
                    return
        self.send_error_xml(404, "NoSuchKey", "Not found or not visible")


class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    print(f"Chaos S3 listening on {PORT}")
    Server(("0.0.0.0", PORT), S3Handler).serve_forever()
PYTHON

# Create the fixture generator
cat <<'PYTHON' > /app/generate_fixtures.py
import boto3
import json
import random
import string
import time
from botocore.client import Config
from botocore.exceptions import ClientError

s3 = boto3.client('s3', endpoint_url='http://localhost:9000', aws_access_key_id='x',
                  aws_secret_access_key='x', config=Config(signature_version='s3v4'))

BUCKET = "fixtures-bucket"
try:
    s3.create_bucket(Bucket=BUCKET)
except ClientError:
    pass

keys = [
    "simple.txt", "UPPERCASE.TXT", "space name.txt", "  leading.txt", "trailing.txt  ",
    "unicode_🔥.txt", "emoji_🎉🎊.txt", "chinese_中文.txt", "japanese_日本語.txt",
    "symbols_!@#$.dat", "percent_%25.txt", "ampersand_&.txt", "brackets_[].txt",
    "folder/nested.json", "a/b/c/d/e/deep.txt", "path/with spaces/file.txt",
    "a" * 100 + ".txt", ".hidden", "no-extension", "dots...file.txt"
]
while len(keys) < 100:
    keys.append("random/" + "".join(random.choice(string.ascii_letters + "_-.") for _ in range(20)))

success, fail = 0, 0
for key in keys:
    start = time.time()
    try:
        s3.put_object(Bucket=BUCKET, Key=key, Body=f"Content for {key}".encode())
        print(json.dumps({"event": "upload", "bucket": BUCKET, "key": key, "size": len(key)+12,
                          "status": "success", "elapsed_ms": round((time.time()-start)*1000, 2)}))
        success += 1
    except Exception as e:
        print(json.dumps({"event": "upload", "bucket": BUCKET, "key": key, "status": "failed", "error": str(e),
                          "elapsed_ms": round((time.time()-start)*1000, 2)}))
        fail += 1

print(json.dumps({"event": "summary", "total": len(keys), "success": success, "failed": fail}))
PYTHON
