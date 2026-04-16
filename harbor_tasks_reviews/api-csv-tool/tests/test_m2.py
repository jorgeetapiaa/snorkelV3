"""Tests for milestone 2. Run this file alone to verify only milestone 2: pytest tests/test_m2.py"""

import urllib.request
import csv
import io
import json
import sqlite3
from pathlib import Path


class TestMilestone2:
    """Tests for milestone 2: Implement Data Transformation to CSV."""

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

    @staticmethod
    def _csv_rows(text: str) -> list[list[str]]:
        return list(csv.reader(io.StringIO(text.replace("\r\n", "\n"))))

    @staticmethod
    def _post_log(message: str) -> None:
        payload = json.dumps(
            {
                "timestamp": "2024-03-23T18:00:00Z",
                "level": "INFO",
                "source": "test",
                "message": message,
            }
        ).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 201

    def test_csv_endpoint_content_type_is_text_csv(self) -> None:
        """GET /api/logs/csv responds with Content-Type that includes text/csv."""
        req = urllib.request.Request("http://127.0.0.1:3000/api/logs/csv")
        with urllib.request.urlopen(req, timeout=5) as resp:
            ct = (resp.headers.get("Content-Type") or "").lower()
        assert "text/csv" in ct, f"GET /api/logs/csv must use text/csv, got {ct!r}"

    def test_csv_endpoint_rows_match_sqlite_database(self) -> None:
        """GET /api/logs/csv data rows match SELECT from /app/data/logs.db (ordered by id)."""
        db_path = Path("/app/data/logs.db")
        assert db_path.exists(), "SQLite database /app/data/logs.db must exist"
        conn = sqlite3.connect(str(db_path))
        cur = conn.execute(
            "SELECT id, timestamp, level, source, message FROM logs ORDER BY id"
        )
        expected = [tuple(str(x) for x in row) for row in cur.fetchall()]
        conn.close()
        req = urllib.request.Request("http://127.0.0.1:3000/api/logs/csv")
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode()
        rows = self._csv_rows(body)
        assert len(rows) >= 1
        assert rows[0] == ["id", "timestamp", "level", "source", "message"]
        actual = [tuple(r) for r in rows[1:]]
        assert actual == expected, (
            "CSV endpoint rows must match SQLite logs row-for-row (same order and values)"
        )

    def test_output_csv_file_matches_csv_endpoint(self) -> None:
        """On-disk /app/output/logs.csv must exist (agent/setup) and match GET /api/logs/csv."""
        csv_path = Path("/app/output/logs.csv")
        assert csv_path.exists(), "/app/output/logs.csv must exist"
        file_text = csv_path.read_text()
        req = urllib.request.Request("http://127.0.0.1:3000/api/logs/csv")
        with urllib.request.urlopen(req, timeout=5) as resp:
            endpoint_text = resp.read().decode()
        erows = self._csv_rows(endpoint_text)
        frows = self._csv_rows(file_text)
        assert erows == frows, "on-disk CSV must match GET /api/logs/csv"

    def test_csv_endpoint_returns_valid_csv(self) -> None:
        """GET /api/logs/csv returns valid CSV with expected headers."""
        probe_message = "m2_probe_csv_has_row_6b8c0d"
        self._post_log(probe_message)
        req = urllib.request.Request("http://127.0.0.1:3000/api/logs/csv")
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode()
        reader = csv.reader(io.StringIO(body))
        rows = list(reader)
        assert len(rows) >= 1
        headers = rows[0]
        expected = ["id", "timestamp", "level", "source", "message"]
        assert headers == expected, f"Expected headers {expected}, got {headers}"
        assert len(rows) >= 2, "Expected at least one data row in CSV"
        self._cleanup_messages([probe_message])

    def test_csv_escaping_for_comma_and_quotes(self) -> None:
        """CSV correctly escapes fields containing commas and double quotes."""
        payload = json.dumps({
            "timestamp": "2024-03-23T14:00:00Z",
            "level": "INFO",
            "source": "test",
            "message": 'value with, comma and "quoted" text',
        }).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=5)
        csv_req = urllib.request.Request("http://127.0.0.1:3000/api/logs/csv")
        with urllib.request.urlopen(csv_req, timeout=5) as resp:
            body = resp.read().decode()
        reader = csv.reader(io.StringIO(body))
        rows = list(reader)
        msg_idx = rows[0].index("message")
        messages = [row[msg_idx] for row in rows[1:]]
        expected = 'value with, comma and "quoted" text'
        assert expected in messages, f"Expected message '{expected}' in CSV rows, got {messages}"

    def test_csv_file_contains_data_from_database(self) -> None:
        """The CSV file contains log data that exists in the database (not static prepopulated)."""
        logs_req = urllib.request.Request("http://127.0.0.1:3000/api/logs")
        with urllib.request.urlopen(logs_req, timeout=5) as resp:
            logs = json.loads(resp.read().decode())
        assert len(logs) >= 1
        sample_msg = logs[0]["message"]
        csv_path = Path("/app/output/logs.csv")
        assert csv_path.exists(), f"CSV file {csv_path} does not exist"
        file_content = csv_path.read_text()
        rows = self._csv_rows(file_content)
        assert len(rows) >= 2, "CSV must have header and at least one data row"
        header = rows[0]
        assert "message" in header, f"Expected 'message' column in CSV header, got {header}"
        msg_idx = header.index("message")
        messages = [r[msg_idx] for r in rows[1:] if len(r) > msg_idx]
        assert sample_msg in messages, (
            "CSV file must contain data from DB; expected a row whose message equals "
            f"{sample_msg!r}"
        )

    def test_csv_rows_separated_by_newlines(self) -> None:
        """CSV uses newline as record separator; parseable and has header + data rows."""
        probe_message = "m2_probe_csv_newlines_2bb4df"
        self._post_log(probe_message)
        req = urllib.request.Request("http://127.0.0.1:3000/api/logs/csv")
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode()
        assert "\n" in body, "CSV must use newlines between records"
        reader = csv.reader(io.StringIO(body))
        rows = list(reader)
        assert len(rows) >= 2, "CSV must have header and at least one data row"
        assert rows[0] == ["id", "timestamp", "level", "source", "message"]
        self._cleanup_messages([probe_message])

    def test_csv_escaping_for_embedded_newlines(self) -> None:
        """CSV correctly escapes fields containing embedded newlines."""
        payload = json.dumps({
            "timestamp": "2024-03-23T15:00:00Z",
            "level": "INFO",
            "source": "test",
            "message": "line1\nline2",
        }).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:3000/api/logs",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=5)
        csv_req = urllib.request.Request("http://127.0.0.1:3000/api/logs/csv")
        with urllib.request.urlopen(csv_req, timeout=5) as resp:
            body = resp.read().decode()
        reader = csv.reader(io.StringIO(body))
        rows = list(reader)
        msg_idx = rows[0].index("message")
        messages = [row[msg_idx] for row in rows[1:]]
        assert "line1\nline2" in messages, (
            f"Message with embedded newline must round-trip; got {messages}"
        )

    def test_csv_production_mechanism(self) -> None:
        """Grading expects GET /api/logs/csv and a saved /app/output/logs.csv (no npm export script required)."""
        req = urllib.request.Request("http://127.0.0.1:3000/api/logs/csv")
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode()
        assert "id,timestamp,level,source,message" in body, (
            "GET /api/logs/csv must return CSV with expected headers"
        )
        assert Path("/app/output/logs.csv").exists(), "File must exist at /app/output/logs.csv"

    def test_csv_file_exists_at_output_path(self) -> None:
        """The CSV file exists at /app/output/logs.csv with headers and data."""
        probe_message = "m2_probe_file_has_row_7d3a4e"
        self._post_log(probe_message)
        csv_path = Path("/app/output/logs.csv")
        assert csv_path.exists(), f"CSV file {csv_path} does not exist"
        content = csv_path.read_text()
        assert "id,timestamp,level,source,message" in content
        lines = content.strip().split("\n")
        assert len(lines) >= 2, "CSV must have headers and at least one data row"
        self._cleanup_messages([probe_message])
