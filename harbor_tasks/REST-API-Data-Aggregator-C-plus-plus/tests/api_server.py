#!/usr/bin/env python3
"""Mock REST API server for C++ aggregation task verifier."""

from __future__ import annotations

import os
from copy import deepcopy

from flask import Flask, jsonify, request

app = Flask(__name__)

API_KEY = os.environ.get("API_KEY", "tb-secret-key")
ERROR_MODE = os.environ.get("API_ERROR_MODE", "normal")
TRANSIENT_FAIL_ONCE = os.environ.get("TRANSIENT_FAIL_ONCE", "1") == "1"

DATA_BY_PAGE = {
    1: {
        "users": [
            {
                "id": "u100",
                "name": "Alice",
                "active": True,
                "activities": [
                    {
                        "type": "login",
                        "timestamp": "2025-01-01T10:00:00Z",
                        "event_id": "ev-u100-login-1",
                    },
                    {
                        "type": "page_view",
                        "timestamp": "2025-01-02T10:00:00Z",
                        "event_id": "ev-u100-pv-1",
                    },
                    {
                        "type": "page_view",
                        "timestamp": "2025-01-02T10:05:00Z",
                        "event_id": "ev-u100-pv-1",
                    },
                ],
            },
            {
                "id": "u101",
                "name": "Inactive User",
                "active": False,
                "activities": [
                    {
                        "type": "login",
                        "timestamp": "2025-01-01T09:00:00Z",
                        "event_id": "ev-u101-login-1",
                    }
                ],
            },
            {
                "id": "u102",
                "name": 'Bob "The, Builder"',
                "active": True,
                "activities": [
                    {
                        "type": "login",
                        "timestamp": "2025-01-03T10:00:00Z",
                        "event_id": "ev-u102-login-1",
                    },
                    {
                        "type": "download",
                        "timestamp": "2025-01-04T10:00:00Z",
                        "event_id": "ev-u102-dl-1",
                    },
                ],
            },
        ],
        "page": 1,
        "total_pages": 3,
    },
    2: {
        "users": [
            {
                "id": "u100",
                "name": "Alice",
                "active": True,
                "activities": [
                    {
                        "type": "download",
                        "timestamp": "2025-01-05T12:00:00Z",
                        "event_id": "ev-u100-dl-1",
                    },
                    {
                        "type": "login",
                        "timestamp": "2025-01-01T10:00:00Z",
                        "event_id": "ev-u100-login-1",
                    },
                ],
            },
            {
                "id": "u102",
                "name": 'Bob "The, Builder"',
                "active": True,
                "activities": [
                    {
                        "type": "logout",
                        "timestamp": "2025-01-06T23:59:59Z",
                        "event_id": "ev-u102-logout-1",
                    }
                ],
            },
            {
                "id": "u103",
                "name": None,
                "active": True,
                "activities": [
                    {
                        "type": "logout",
                        "timestamp": "2025-01-08T08:00:00Z",
                        "event_id": "ev-u103-logout-1",
                    }
                ],
            },
        ],
        "page": 2,
        "total_pages": 3,
    },
    3: {
        "users": [
            {
                "id": "u104",
                "name": "Dana",
                "active": True,
                "activities": [
                    {
                        "type": "page_view",
                        "timestamp": "2025-01-05T09:00:00Z",
                        "event_id": "ev-u104-pv-1",
                    },
                    {
                        "type": "login",
                        "timestamp": "2025-01-07T09:00:00Z",
                        "event_id": "ev-u104-login-1",
                    },
                ],
            },
            {
                "id": "u105",
                "name": "Charlie",
                "active": True,
                "activities": [
                    {
                        "type": "login",
                        "timestamp": "2025-01-09T11:00:00Z",
                        "event_id": "ev-u105-login-1",
                    },
                    {
                        "type": "share",
                        "timestamp": "2025-01-09T11:05:00Z",
                        "event_id": "ev-u105-share-1",
                    },
                ],
            },
        ],
        "page": 3,
        "total_pages": 3,
    },
}

state = {
    "activities_request_count": 0,
    "transient_failure_count": 0,
    "page_attempts": {},
}


def _check_auth() -> tuple[dict, int] | None:
    token = request.headers.get("X-API-Key")
    if token != API_KEY:
        return jsonify({"error": "unauthorized"}), 401
    return None


@app.get("/health")
def health() -> tuple[dict, int]:
    return jsonify({"status": "ok"}), 200


@app.get("/api/__stats")
def stats() -> tuple[dict, int]:
    return (
        jsonify(
            {
                "activities_request_count": state["activities_request_count"],
                "transient_failure_count": state["transient_failure_count"],
                "total_pages": 3,
            }
        ),
        200,
    )


@app.post("/api/__reset")
def reset() -> tuple[dict, int]:
    state["activities_request_count"] = 0
    state["transient_failure_count"] = 0
    state["page_attempts"] = {}
    return jsonify({"ok": True}), 200


@app.get("/api/activities")
def activities() -> tuple[dict, int]:
    auth_err = _check_auth()
    if auth_err is not None:
        return auth_err

    state["activities_request_count"] += 1

    page_raw = request.args.get("page", "1")
    try:
        page = int(page_raw)
    except ValueError:
        return jsonify({"error": "invalid page"}), 400

    if ERROR_MODE == "always_500":
        return jsonify({"error": "forced 500 mode"}), 500
    if ERROR_MODE == "always_503":
        return jsonify({"error": "forced 503 mode"}), 503

    if page not in DATA_BY_PAGE:
        return jsonify({"error": "page not found"}), 404

    attempts_for_page = state["page_attempts"].get(page, 0) + 1
    state["page_attempts"][page] = attempts_for_page
    if TRANSIENT_FAIL_ONCE and attempts_for_page == 1:
        state["transient_failure_count"] += 1
        return jsonify({"error": f"transient failure for page {page}"}), 503

    return jsonify(deepcopy(DATA_BY_PAGE[page])), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
