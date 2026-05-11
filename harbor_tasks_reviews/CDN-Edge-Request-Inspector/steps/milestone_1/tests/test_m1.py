"""Milestone 1: Parser locking and cleanup, malformed-line resilience, thread-safe counters."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from app.locks import companion_cdn_path
from app.parser import CdnParser, _GLOBAL_STATS, reset_stats


def _line() -> str:
    return (
        '{"timestamp":"2024-01-01T00:00:00Z","request_id":"r1","edge_node_id":"edge-1",'
        '"origin_id":"origin-api","path":"/index.js","cache_status":"HIT","status_code":200,'
        '"ttfb_ms":25.0,"bytes_served":1024}'
    )


def _write(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n")


class TestMilestone1:
    """Parser correctly gates files, cleans up locks, and maintains accurate counters."""

    def setup_method(self) -> None:
        reset_stats()

    def test_lock_uses_dot_cdn_suffix(self, tmp_path: Path) -> None:
        """Companion lock created for a log file must end with the .cdn extension."""
        arbitrary = str(tmp_path / "requests.ndjson")
        assert companion_cdn_path(arbitrary).endswith(".cdn")

    def test_companion_lock_uses_full_file_path(self, tmp_path: Path) -> None:
        """Lock detection must use the resolved absolute path, not just the filename stem."""
        log = tmp_path / "requests.ndjson"
        _write(log, [_line()])
        correct_lock = Path(str(log.resolve()) + ".cdn")
        correct_lock.write_text("locked")
        parser = CdnParser(str(tmp_path))
        with pytest.raises(RuntimeError):
            list(parser.parse_file(str(log)))
        correct_lock.unlink()

    def test_preexisting_lock_raises_runtimeerror(self, tmp_path: Path) -> None:
        """A pre-existing .cdn companion must cause parse_file to raise RuntimeError."""
        log = tmp_path / "requests.ndjson"
        _write(log, [_line()])
        lock = Path(companion_cdn_path(str(log)))
        lock.write_text("locked")
        parser = CdnParser(str(tmp_path))
        with pytest.raises(RuntimeError):
            list(parser.parse_file(str(log)))
        lock.unlink()

    def test_held_lock_leaves_counters_unchanged(self, tmp_path: Path) -> None:
        """RuntimeError from a held lock must not increment parsed or errors counters."""
        log = tmp_path / "requests.ndjson"
        _write(log, [_line()])
        lock = Path(companion_cdn_path(str(log)))
        lock.write_text("locked")
        parser = CdnParser(str(tmp_path))
        with pytest.raises(RuntimeError):
            list(parser.parse_file(str(log)))
        assert _GLOBAL_STATS["parsed"] == 0
        assert _GLOBAL_STATS["errors"] == 0
        lock.unlink()

    def test_lock_released_after_clean_parse(self, tmp_path: Path) -> None:
        """The .cdn companion must be removed after a successful parse completes."""
        log = tmp_path / "requests.ndjson"
        _write(log, [_line()])
        parser = CdnParser(str(tmp_path))
        list(parser.parse_file(str(log)))
        lock = Path(str(log.resolve()) + ".cdn")
        assert not lock.exists()

    def test_lock_released_on_missing_file(self, tmp_path: Path) -> None:
        """The .cdn companion must be removed even when the target file does not exist."""
        missing = tmp_path / "ghost.ndjson"
        parser = CdnParser(str(tmp_path))
        with pytest.raises(Exception):
            list(parser.parse_file(str(missing)))
        lock = Path(str(missing.resolve()) + ".cdn")
        assert not lock.exists()

    def test_lock_released_on_all_malformed_lines(self, tmp_path: Path) -> None:
        """The .cdn companion must be removed even when every line is malformed JSON."""
        log = tmp_path / "bad.ndjson"
        _write(log, ["not json", "also not json"])
        parser = CdnParser(str(tmp_path))
        list(parser.parse_file(str(log)))
        lock = Path(str(log.resolve()) + ".cdn")
        assert not lock.exists()

    def test_blank_lines_are_skipped(self, tmp_path: Path) -> None:
        """Blank lines must not produce rows or touch either counter."""
        log = tmp_path / "blanks.ndjson"
        log.write_text("\n\n" + _line() + "\n\n")
        parser = CdnParser(str(tmp_path))
        rows = list(parser.parse_file(str(log)))
        assert len(rows) == 1
        assert _GLOBAL_STATS["parsed"] == 1
        assert _GLOBAL_STATS["errors"] == 0

    def test_malformed_json_increments_errors(self, tmp_path: Path) -> None:
        """A malformed JSON line must increment the errors counter by one."""
        log = tmp_path / "bad.ndjson"
        _write(log, ["not valid json"])
        parser = CdnParser(str(tmp_path))
        list(parser.parse_file(str(log)))
        assert _GLOBAL_STATS["errors"] == 1

    def test_malformed_json_skips_line_yields_neighbors(self, tmp_path: Path) -> None:
        """A malformed line is dropped; valid neighboring lines are still yielded."""
        log = tmp_path / "mixed.ndjson"
        _write(log, [_line(), "bad json here", _line()])
        parser = CdnParser(str(tmp_path))
        rows = list(parser.parse_file(str(log)))
        assert len(rows) == 2
        assert _GLOBAL_STATS["errors"] == 1

    def test_parsed_counter_increments_per_valid_line(self, tmp_path: Path) -> None:
        """The parsed counter must increase by the number of valid JSON lines."""
        log = tmp_path / "multi.ndjson"
        _write(log, [_line(), _line(), _line()])
        parser = CdnParser(str(tmp_path))
        list(parser.parse_file(str(log)))
        assert _GLOBAL_STATS["parsed"] == 3

    def test_parsed_counter_thread_safe(self, tmp_path: Path) -> None:
        """Concurrent parses must not lose parsed-counter increments."""
        valid = [_line()] * 50
        log_a = tmp_path / "a.ndjson"
        log_b = tmp_path / "b.ndjson"
        _write(log_a, valid)
        _write(log_b, valid)
        parser = CdnParser(str(tmp_path))
        thread_errors: list[Exception] = []

        def parse(path: str) -> None:
            try:
                list(parser.parse_file(path))
            except Exception as exc:
                thread_errors.append(exc)

        t1 = threading.Thread(target=parse, args=(str(log_a),))
        t2 = threading.Thread(target=parse, args=(str(log_b),))
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        assert not thread_errors
        assert _GLOBAL_STATS["parsed"] == 100

    def test_errors_counter_thread_safe(self, tmp_path: Path) -> None:
        """Concurrent parses must not lose errors-counter increments."""
        bad = ["not json"] * 50
        log_a = tmp_path / "a.ndjson"
        log_b = tmp_path / "b.ndjson"
        _write(log_a, bad)
        _write(log_b, bad)
        parser = CdnParser(str(tmp_path))
        thread_errors: list[Exception] = []

        def parse(path: str) -> None:
            try:
                list(parser.parse_file(path))
            except Exception as exc:
                thread_errors.append(exc)

        t1 = threading.Thread(target=parse, args=(str(log_a),))
        t2 = threading.Thread(target=parse, args=(str(log_b),))
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        assert not thread_errors
        assert _GLOBAL_STATS["errors"] == 100

    def test_get_stats_returns_snapshot_not_live_dict(self, tmp_path: Path) -> None:
        """Modifying the dict returned by get_stats must not affect the real counters."""
        log = tmp_path / "snap.ndjson"
        _write(log, [_line()])
        parser = CdnParser(str(tmp_path))
        list(parser.parse_file(str(log)))
        snap = parser.get_stats()
        before = snap["parsed"]
        snap["parsed"] = 9999
        assert _GLOBAL_STATS["parsed"] == before

    def test_timestamp_normalized_in_yielded_rows(self, tmp_path: Path) -> None:
        """Timestamps in yielded rows must carry a +00:00 UTC offset."""
        log = tmp_path / "ts.ndjson"
        _write(log, [_line()])
        parser = CdnParser(str(tmp_path))
        rows = list(parser.parse_file(str(log)))
        assert rows[0]["timestamp"].endswith("+00:00")
