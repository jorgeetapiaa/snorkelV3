"""Tests for milestone 1. Run this file alone to verify only milestone 1: pytest tests/test_m1.py"""

import urllib.request
import urllib.error
import json
import sqlite3
from pathlib import Path


class TestMilestone1:
    """Tests for milestone 1: Build API for Log Data Ingestion."""

    @staticmethod
    def _iter_app_source_files():
        app_dir = Path("/app")
        for pattern in ("*.js", "*.ts"):
            for path in app_dir.rglob(pattern):
                if "node_modules" in path.parts:
                    continue
                yield path

    @staticmethod
    def _cleanup_messages(messages: list[str]) -> None:
        """Remove test-inserted rows so later milestones are unaffected."""
        db_path = Path("/app/data/logs.db")
        if not db_path.exists():
            return
        conn = sqlite3.connect(str(db_path))
        try:
            conn.executemany("DELETE FROM logs WHERE message = ?", [(m,) for m in messages])
            conn.commit()
        finally:
            conn.close()

    def test_json_endpoints_use_application_json_content_type(self) -> None:
        """GET /api/health, GET /api/logs, and successful POST /api/logs use application/json."""
        health_req = urllib.request.Request("http://127.0.0.1:3000/api/health")
        with urllib.request.urlopen(health_req, timeout=5) as resp:
            ct = (resp.headers.get("Content-Type") or "").lower()
            assert "application/json" in ct, f"/api/health Content-Type must be JSON, got {ct!r}"
        logs_req = urllib.request.Request("http://127.0.0.1:3000/api/logs")
        with urllib.request.urlopen(logs_req, timeout=5) as resp:
            ct = (resp.headers.get("Content-Type") or "").lower()
            assert "application/json" in ct, f"/api/logs Content-Type must be JSON, got {ct!r}"
        probe_single = "m1_ct_probe_msg_unique"
        probe_array_a = "m1_ct_probe_array_msg_a"
        probe_array_b = "m1_ct_probe_array_msg_b"
        payload = json.dumps({
            "timestamp": "2024-03-23T16:00:00Z",
            "level": "INFO",
            "source": "content_type_probe",
            "message": probe_single,
        }).encode()
        post_req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(post_req, timeout=5) as resp:
            assert resp.status == 201
            ct = (resp.headers.get("Content-Type") or "").lower()
            assert "application/json" in ct, f"POST /api/logs success Content-Type must be JSON, got {ct!r}"

        array_payload = json.dumps([
            {
                "timestamp": "2024-03-23T16:01:00Z",
                "level": "INFO",
                "source": "content_type_probe",
                "message": probe_array_a,
            },
            {
                "timestamp": "2024-03-23T16:02:00Z",
                "level": "INFO",
                "source": "content_type_probe",
                "message": probe_array_b,
            },
        ]).encode()
        array_post = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=array_payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(array_post, timeout=5) as resp:
            assert resp.status == 201
            ct = (resp.headers.get("Content-Type") or "").lower()
            assert "application/json" in ct, (
                "POST /api/logs (array body) success Content-Type must be JSON, got "
                f"{ct!r}"
            )
            body = json.loads(resp.read().decode())
            assert body.get("count") == 2
        self._cleanup_messages([probe_single, probe_array_a, probe_array_b])

    def test_api_health_responds(self) -> None:
        """GET /api/health returns 200, application/json, and JSON with status ok."""
        req = urllib.request.Request("http://127.0.0.1:3000/api/health")
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            ct = (resp.headers.get("Content-Type") or "").lower()
            assert "application/json" in ct, f"/api/health Content-Type must be JSON, got {ct!r}"
            data = json.loads(resp.read().decode())
        assert isinstance(data, dict), f"/api/health body must be a JSON object, got {type(data)}"
        assert data.get("status") == "ok"

    def test_server_listens_on_default_port_3000(self) -> None:
        """Server uses default port 3000 when started with no PORT override."""
        pkg = json.loads(Path("/app/package.json").read_text())
        start_cmd = pkg.get("scripts", {}).get("start", "")
        assert "PORT=" not in start_cmd, (
            "scripts.start must not assign PORT in the shell (e.g. avoid PORT=3000); "
            "use port 3000 by default in code when PORT is unset"
        )
        req = urllib.request.Request("http://127.0.0.1:3000/api/health")
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200

    def test_get_logs_matches_sqlite_database_file(self) -> None:
        """GET /api/logs rows match SELECT from /app/data/logs.db (runtime data path)."""
        db_path = Path("/app/data/logs.db")
        assert db_path.exists(), "SQLite file /app/data/logs.db must exist"
        conn = sqlite3.connect(str(db_path))
        cur = conn.execute(
            "SELECT id, timestamp, level, source, message FROM logs ORDER BY id"
        )
        db_rows = cur.fetchall()
        conn.close()
        req = urllib.request.Request("http://127.0.0.1:3000/api/logs")
        with urllib.request.urlopen(req, timeout=5) as resp:
            logs = json.loads(resp.read().decode())
        assert isinstance(logs, list)
        assert len(logs) == len(db_rows), (
            f"GET /api/logs length {len(logs)} != SQLite row count {len(db_rows)}"
        )
        for row, entry in zip(db_rows, logs):
            id_, ts, level, source, message = row
            assert entry.get("id") == id_
            assert entry.get("timestamp") == ts
            assert entry.get("level") == level
            assert entry.get("source") == source
            assert entry.get("message") == message

    def test_post_logs_single_object_returns_201_and_persists(self) -> None:
        """POST /api/logs with single object returns 201 and the log appears in GET."""
        single_message = "m1_verify_single_POST_abc123"
        payload = json.dumps({
            "timestamp": "2024-03-23T12:00:00Z",
            "level": "INFO",
            "source": "test",
            "message": single_message,
        }).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 201
            ct = (resp.headers.get("Content-Type") or "").lower()
            assert "application/json" in ct, (
                f"POST /api/logs (single) success Content-Type must be JSON, got {ct!r}"
            )
            body = json.loads(resp.read().decode())
            assert body.get("ok") is True
        get_req = urllib.request.Request("http://127.0.0.1:3000/api/logs")
        with urllib.request.urlopen(get_req, timeout=5) as resp:
            logs = json.loads(resp.read().decode())
        messages = [e["message"] for e in logs]
        assert single_message in messages
        self._cleanup_messages([single_message])

    def test_post_logs_array_returns_201_and_persists(self) -> None:
        """POST /api/logs with array returns 201 and all entries appear in GET."""
        array_one = "m1_verify_array_one"
        array_two = "m1_verify_array_two"
        payload = json.dumps([
            {"timestamp": "2024-03-23T13:00:00Z", "level": "WARN", "source": "test", "message": array_one},
            {"timestamp": "2024-03-23T13:01:00Z", "level": "ERROR", "source": "test", "message": array_two},
        ]).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 201
            ct = (resp.headers.get("Content-Type") or "").lower()
            assert "application/json" in ct, (
                f"POST /api/logs (array) success Content-Type must be JSON, got {ct!r}"
            )
            body = json.loads(resp.read().decode())
            assert body.get("count") == 2
        get_req = urllib.request.Request("http://127.0.0.1:3000/api/logs")
        with urllib.request.urlopen(get_req, timeout=5) as resp:
            logs = json.loads(resp.read().decode())
        messages = [e["message"] for e in logs]
        assert array_one in messages and array_two in messages
        self._cleanup_messages([array_one, array_two])

    def test_api_logs_stored_and_retrievable(self) -> None:
        """Logs can be retrieved via GET /api/logs with required fields.

        Do not assume the database is pre-seeded with any number of rows.
        """
        probe_message = "m1_probe_min_rows_9f2a1c"
        payload = json.dumps(
            {
                "timestamp": "2024-03-23T17:00:00Z",
                "level": "INFO",
                "source": "test",
                "message": probe_message,
            }
        ).encode()
        post_req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(post_req, timeout=5) as resp:
            assert resp.status == 201

        req = urllib.request.Request("http://127.0.0.1:3000/api/logs")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
        assert isinstance(data, list)
        assert len(data) >= 1

        found = next((e for e in data if e.get("message") == probe_message), None)
        assert found is not None, "Expected probe log to be returned by GET /api/logs"
        assert "id" in found
        assert "timestamp" in found
        assert "level" in found
        assert "source" in found
        assert "message" in found
        self._cleanup_messages([probe_message])

    def test_database_schema_has_logs_table_with_required_columns(self) -> None:
        """The SQLite database has a logs table with id, timestamp, level, source, message."""
        db_path = Path("/app/data/logs.db")
        assert db_path.exists(), f"Database {db_path} does not exist"
        conn = sqlite3.connect(str(db_path))
        cur = conn.execute("PRAGMA table_info(logs)")
        columns = {row[1] for row in cur.fetchall()}
        conn.close()
        required = {"id", "timestamp", "level", "source", "message"}
        assert required.issubset(columns), f"Expected columns {required}, got {columns}"

    def test_logs_table_id_is_integer_primary_key_and_other_columns_text(self) -> None:
        """logs.id is INTEGER (or INT) PRIMARY KEY; timestamp, level, source, message are TEXT."""
        db_path = Path("/app/data/logs.db")
        assert db_path.exists(), f"Database {db_path} does not exist"
        conn = sqlite3.connect(str(db_path))
        cur = conn.execute("PRAGMA table_info(logs)")
        rows = {row[1]: row for row in cur.fetchall()}
        conn.close()
        required = {"id", "timestamp", "level", "source", "message"}
        assert required.issubset(rows.keys()), f"Missing columns, got {set(rows.keys())}"
        id_info = rows["id"]
        id_type = (id_info[2] or "").upper()
        assert id_type in ("INTEGER", "INT"), (
            f"id column must be declared INTEGER (or INT), got {id_info[2]!r}"
        )
        assert id_info[5] == 1, "id must be the primary key (PRAGMA table_info pk flag)"
        for name in ("timestamp", "level", "source", "message"):
            col_type = (rows[name][2] or "").upper()
            assert col_type == "TEXT", (
                f"{name} column must be declared TEXT, got {rows[name][2]!r}"
            )

    def test_server_startable_via_npm_start(self) -> None:
        """package.json has a start script so the server can be started via npm start."""
        pkg_path = Path("/app/package.json")
        assert pkg_path.exists(), "package.json must exist"
        pkg = json.loads(pkg_path.read_text())
        assert "scripts" in pkg and "start" in pkg["scripts"], (
            "package.json must define scripts.start for npm start"
        )

    def test_package_json_has_pinned_dependencies(self) -> None:
        """package.json has express, better-sqlite3 or sqlite3, and pinned versions."""
        pkg_path = Path("/app/package.json")
        assert pkg_path.exists(), "package.json must exist"
        pkg = json.loads(pkg_path.read_text())
        deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
        assert "express" in deps, "package.json must depend on express"
        assert "better-sqlite3" in deps or "sqlite3" in deps, (
            "package.json must depend on better-sqlite3 or sqlite3"
        )
        for name, ver in deps.items():
            assert not ver.startswith("^") and not ver.startswith("~"), (
                f"Dependency {name} must use pinned version (no ^ or ~), got {ver}"
            )

    def test_server_uses_express_in_source(self) -> None:
        """Server source imports/uses express (not just declared as a dependency)."""
        found = False
        for path in self._iter_app_source_files():
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            lowered = text.lower()
            if ("require('express')" in lowered or 'require("express")' in lowered) or (
                "from 'express'" in lowered or 'from "express"' in lowered
            ):
                found = True
                break
        assert found, "Server source must import express (e.g. require('express') or from 'express')"

    def test_server_uses_absolute_db_path_in_source(self) -> None:
        """Server source references the absolute SQLite path /app/data/logs.db."""
        target = "/app/data/logs.db"
        found = False
        for path in self._iter_app_source_files():
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if target in text:
                found = True
                break
        assert found, f"Server source must reference {target}"

    def test_post_rejects_invalid_json_body(self) -> None:
        """POST /api/logs rejects malformed JSON with 4xx."""
        req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=b'{"timestamp":',
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            urllib.request.urlopen(req, timeout=5)
        except urllib.error.HTTPError as e:
            assert 400 <= e.code < 500, f"Expected 4xx for invalid JSON, got {e.code}"
            return
        raise AssertionError("POST with malformed JSON should return 4xx")

    def test_get_logs_ordered_by_id(self) -> None:
        """GET /api/logs returns entries in ascending id order (deterministic)."""
        req = urllib.request.Request("http://127.0.0.1:3000/api/logs")
        with urllib.request.urlopen(req, timeout=5) as resp:
            logs = json.loads(resp.read().decode())
        assert isinstance(logs, list)
        ids = [e["id"] for e in logs]
        assert ids == sorted(ids), "GET /api/logs must return logs sorted by id ascending"

    def test_post_rejects_missing_required_fields(self) -> None:
        """POST /api/logs rejects requests with missing required fields (4xx)."""
        payload = json.dumps({"timestamp": "2024-03-23T12:00:00Z", "level": "INFO"}).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            urllib.request.urlopen(req, timeout=5)
        except urllib.error.HTTPError as e:
            assert 400 <= e.code < 500, f"Expected 4xx for missing fields, got {e.code}"
            return
        raise AssertionError("POST with missing required fields should return 4xx")

    def test_database_stored_under_app_data(self) -> None:
        """Database is stored at /app/data/logs.db; /app/data exists and is created if missing."""
        data_dir = Path("/app/data")
        db_path = Path("/app/data/logs.db")
        assert data_dir.exists(), "/app/data must exist"
        assert data_dir.is_dir(), "/app/data must be a directory"
        assert db_path.exists(), "logs.db must exist at /app/data/logs.db"
        assert db_path.is_file(), "logs.db must be a file"

    def test_entry_point_typescript_or_javascript(self) -> None:
        """Server is implemented in TypeScript or JavaScript (.js or .ts)."""
        app_dir = Path("/app")
        for pattern in ("*.js", "*.ts"):
            for path in app_dir.rglob(pattern):
                if "node_modules" in path.parts:
                    continue
                return
        raise AssertionError("No .js or .ts source file found under /app")

    def test_database_file_exists(self) -> None:
        """The SQLite database file exists at /app/data/logs.db and is non-empty."""
        db_path = Path("/app/data/logs.db")
        assert db_path.exists(), f"Database {db_path} does not exist"
        assert db_path.stat().st_size > 0, "Database file is empty"
