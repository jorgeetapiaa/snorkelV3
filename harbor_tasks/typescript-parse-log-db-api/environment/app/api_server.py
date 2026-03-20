"""Flask API serving user metadata for log enrichment in TypeScript parse-log task."""

import json
import os
import time
from pathlib import Path
from threading import Lock

from flask import Flask, Response, jsonify

app = Flask(__name__)

_user_request_count = 0
_transient_error_count = 0
_u010_request_count = 0
_malformed_json_count = 0
_u010_first_request_ts = None
_u010_second_request_ts = None
_lock = Lock()

# User ID used for transient/malformed injection (must exist in seed)
INJECTION_USER_ID = "u010"


def _load_user_data() -> dict:
    """Load user metadata from API_SEED_PATH if set; otherwise return empty data."""
    seed_path = os.environ.get("API_SEED_PATH")
    if seed_path and Path(seed_path).exists():
        with open(seed_path, encoding="utf-8") as f:
            return json.load(f)
    return {"users": []}


USER_DATA = _load_user_data()
USER_MAP = {u["id"]: {"id": u["id"], "name": u.get("name") or "", "active": u.get("active", True)} for u in USER_DATA.get("users", [])}


@app.route("/health")
def health():
    """Health check endpoint for server readiness."""
    return jsonify({"status": "ok"}), 200


@app.route("/api/users/<user_id>")
def get_user(user_id):
    """Return user metadata for enrichment: {id, name, active}."""
    global _user_request_count
    global _transient_error_count
    global _u010_request_count
    global _malformed_json_count
    global _u010_first_request_ts
    global _u010_second_request_ts

    with _lock:
        _user_request_count += 1
        if user_id == INJECTION_USER_ID:
            _u010_request_count += 1
            if _u010_request_count == 1:
                _u010_first_request_ts = time.time()
            elif _u010_request_count == 2:
                _u010_second_request_ts = time.time()

    api_mode = os.environ.get("API_MODE", "transient_once")

    if user_id == INJECTION_USER_ID:
        if api_mode == "persistent_503":
            return jsonify({"error": "upstream unavailable"}), 503

        if api_mode == "transient_once" and _u010_request_count == 1:
            with _lock:
                _transient_error_count += 1
            return jsonify({"error": "temporary upstream failure"}), 503

        if api_mode == "malformed_json_once" and _u010_request_count == 1:
            with _lock:
                _malformed_json_count += 1
            return Response("{not-valid-json", status=200, mimetype="application/json")

    # Return user metadata
    if user_id in USER_MAP:
        return jsonify(USER_MAP[user_id])
    # Unknown user: return minimal record
    return jsonify({"id": user_id, "name": "", "active": True})


@app.route("/api/__stats")
def get_stats():
    """Return request counts for anti-cheating checks."""
    with _lock:
        count = _user_request_count
        transient = _transient_error_count
        u010_count = _u010_request_count
        malformed_count = _malformed_json_count
        u010_first = _u010_first_request_ts
        u010_second = _u010_second_request_ts
    retry_delay_ms = None
    if u010_first is not None and u010_second is not None:
        retry_delay_ms = int((u010_second - u010_first) * 1000)
    return jsonify(
        {
            "user_request_count": count,
            "transient_error_count": transient,
            "u010_request_count": u010_count,
            "malformed_json_count": malformed_count,
            "u010_retry_delay_ms": retry_delay_ms,
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
