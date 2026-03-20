"""Flask API serving paginated user metadata for TypeScript log parse enrichment task."""

import json
import os
import time
from pathlib import Path
from threading import Lock

from flask import Flask, Response, jsonify, request

app = Flask(__name__)

_users_request_count = 0
_transient_error_count = 0
_page_2_request_count = 0
_timeout_injected_count = 0
_malformed_json_count = 0
_page_2_first_request_ts = None
_page_2_second_request_ts = None
_users_lock = Lock()


def _load_user_data() -> dict:
    """Load user metadata from API_SEED_PATH if set; otherwise return empty data."""
    seed_path = os.environ.get("API_SEED_PATH")
    if seed_path and Path(seed_path).exists():
        with open(seed_path, encoding="utf-8") as f:
            return json.load(f)
    return {"users": []}


USER_DATA = _load_user_data()
PAGE_SIZE = 2
TOTAL_PAGES = 3 if len(USER_DATA["users"]) >= 6 else 1

MALFORMED_USER_ON_PAGE_2 = {
    "id": "u010",
    "name": "Malformed Activities",
    "active": "not-a-boolean",
}

U003_DUPLICATE_ON_PAGE_3 = {
    "id": "u003",
    "name": "Carol Davis",
    "active": True,
}


@app.route("/health")
def health():
    """Health check endpoint for server readiness."""
    return jsonify({"status": "ok"}), 200


@app.route("/api/users")
def get_users():
    """Return user metadata as JSON, paginated (for enrichment)."""
    global _users_request_count
    global _transient_error_count
    global _page_2_request_count
    global _timeout_injected_count
    global _malformed_json_count
    global _page_2_first_request_ts
    global _page_2_second_request_ts
    with _users_lock:
        _users_request_count += 1

    users = USER_DATA["users"]
    api_mode = os.environ.get("API_MODE", "transient_once")
    page = request.args.get("page", "1")
    try:
        page = max(1, min(int(page), TOTAL_PAGES))
    except ValueError:
        page = 1

    if page == 2:
        with _users_lock:
            _page_2_request_count += 1
            if _page_2_request_count == 1:
                _page_2_first_request_ts = time.time()
            elif _page_2_request_count == 2:
                _page_2_second_request_ts = time.time()

        if api_mode == "persistent_503":
            return jsonify({"error": "upstream unavailable"}), 503

        if api_mode == "transient_once" and _page_2_request_count == 1:
            with _users_lock:
                _transient_error_count += 1
            return jsonify({"error": "temporary upstream failure"}), 503

        if api_mode == "timeout_once" and _page_2_request_count == 1:
            with _users_lock:
                _timeout_injected_count += 1
            time.sleep(3.0)

        if api_mode == "malformed_json_once" and _page_2_request_count == 1:
            with _users_lock:
                _malformed_json_count += 1
            return Response("{not-valid-json", status=200, mimetype="application/json")

    start = (page - 1) * PAGE_SIZE
    end = start + PAGE_SIZE if page < TOTAL_PAGES else len(users)
    page_users = list(users[start:end])

    if page == 2:
        page_users.append(dict(MALFORMED_USER_ON_PAGE_2))

    if page == 3:
        page_users.insert(0, dict(U003_DUPLICATE_ON_PAGE_3))

    return jsonify(
        {
            "users": page_users,
            "page": page,
            "total_pages": TOTAL_PAGES,
        }
    )


@app.route("/api/__stats")
def get_stats():
    """Return count of /api/users requests for anti-cheating checks."""
    with _users_lock:
        count = _users_request_count
        transient = _transient_error_count
        page2 = _page_2_request_count
        timeout_count = _timeout_injected_count
        malformed_count = _malformed_json_count
        page2_first = _page_2_first_request_ts
        page2_second = _page_2_second_request_ts
    page2_retry_delay_ms = None
    if page2_first is not None and page2_second is not None:
        page2_retry_delay_ms = int((page2_second - page2_first) * 1000)
    return jsonify(
        {
            "users_request_count": count,
            "transient_error_count": transient,
            "page_2_request_count": page2,
            "timeout_injected_count": timeout_count,
            "malformed_json_count": malformed_count,
            "page_2_retry_delay_ms": page2_retry_delay_ms,
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
