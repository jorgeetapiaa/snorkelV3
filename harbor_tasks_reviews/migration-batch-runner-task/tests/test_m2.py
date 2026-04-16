"""Tests for Milestone 2. Run alone: pytest /tests/test_m2.py"""
import sys
sys.path.insert(0, "/app")

from app import make_service


class TestMilestone2:
    """Milestone 2: persistence, history integrity, and realtime delivery."""

    def test_version_equals_history_length(self) -> None:
        """After every accepted edit, version must equal len(history)."""
        svc = make_service()
        svc.create_run("ent-ver")
        for i, text in enumerate(["A", "B", "C"], start=1):
            svc.submit_batch("ent-ver", "alice", i - 1, text, i - 1)
            doc = svc.fetch_run("ent-ver")
            history = svc.fetch_history("ent-ver")
            assert doc["version"] == len(history) == i, (
                f"After edit {i}: version={doc['version']}, len(history)={len(history)}"
            )

    def test_history_version_sequence_is_contiguous(self) -> None:
        """History entries must carry version numbers 1, 2, 3, ... in order."""
        svc = make_service()
        svc.create_run("ent-hist")
        svc.submit_batch("ent-hist", "alice", 0, "A", 0)
        svc.submit_batch("ent-hist", "alice", 1, "B", 1)
        svc.submit_batch("ent-hist", "alice", 2, "C", 2)
        history = svc.fetch_history("ent-hist")
        assert [item["version"] for item in history] == [1, 2, 3]
        assert svc.history_valid("ent-hist") is True

    def test_replay_content_matches_live(self) -> None:
        """Replaying stored history must produce the same content as the live document."""
        svc = make_service()
        svc.create_run("ent-rep")
        svc.submit_batch("ent-rep", "alice", 0, "A", 0)
        svc.submit_batch("ent-rep", "alice", 1, "B", 1)
        svc.submit_batch("ent-rep", "alice", 2, "C", 2)
        live = svc.fetch_run("ent-rep")
        replayed = svc.replay("ent-rep")
        assert replayed["content"] == live["content"] == "ABC"

    def test_replay_version_matches_live(self) -> None:
        """Replaying stored history must produce the same version as the live document."""
        svc = make_service()
        svc.create_run("ent-repv")
        svc.submit_batch("ent-repv", "alice", 0, "A", 0)
        svc.submit_batch("ent-repv", "alice", 1, "B", 1)
        live = svc.fetch_run("ent-repv")
        replayed = svc.replay("ent-repv")
        assert replayed["version"] == live["version"] == 2

    def test_reconnect_since_seq_is_exclusive(self) -> None:
        """reconnect(since_seq=N) must return only operations with seq > N."""
        svc = make_service()
        svc.create_run("ent-recon")
        svc.connect("alice", "ent-recon")
        svc.submit_batch("ent-recon", "alice", 0, "A", 0)
        svc.submit_batch("ent-recon", "alice", 1, "B", 1)
        svc.submit_batch("ent-recon", "alice", 2, "C", 2)
        svc.submit_batch("ent-recon", "alice", 3, "D", 3)
        missing = svc.reconnect("bob", "ent-recon", since_seq=2)
        assert [item["seq"] for item in missing] == [3, 4]
        assert "".join(item["text"] for item in missing) == "CD"

    def test_reconnect_returns_ascending_order(self) -> None:
        """Operations returned by reconnect must be in ascending sequence order."""
        svc = make_service()
        svc.create_run("ent-asc")
        svc.submit_batch("ent-asc", "alice", 0, "A", 0)
        svc.submit_batch("ent-asc", "alice", 1, "B", 1)
        svc.submit_batch("ent-asc", "alice", 2, "C", 2)
        ops = svc.reconnect("bob", "ent-asc", since_seq=0)
        seqs = [item["seq"] for item in ops]
        assert seqs == sorted(seqs), f"Expected ascending seqs, got {seqs}"

    def test_connect_returns_full_backlog(self) -> None:
        """A fresh connect() must return the complete backlog including seq=1."""
        svc = make_service()
        svc.create_run("ent-full")
        svc.submit_batch("ent-full", "alice", 0, "A", 0)
        svc.submit_batch("ent-full", "alice", 1, "B", 1)
        svc.submit_batch("ent-full", "alice", 2, "C", 2)
        backlog = svc.connect("bob", "ent-full")
        assert [item["seq"] for item in backlog] == [1, 2, 3]
        assert "".join(item["text"] for item in backlog) == "ABC"

    def test_replay_matches_live_after_parallel_same_position_inserts(self) -> None:
        """Replay must rebuild the same state even after overlapping concurrent inserts."""
        import concurrent.futures

        svc = make_service()
        svc.create_run("ent-replay-par")
        ops = [("alice", 0, "A", 0), ("bob", 0, "BB", 0), ("carol", 0, "C", 0)]

        def submit(op):
            aid, batch_pos, text, bv = op
            return svc.submit_batch("ent-replay-par", aid, batch_pos, text, bv)

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
            list(ex.map(submit, ops))

        live = svc.fetch_run("ent-replay-par")
        replayed = svc.replay("ent-replay-par")
        assert replayed == {"content": live["content"], "version": live["version"]}

    def test_fetch_history_returns_defensive_copy(self) -> None:
        """Mutating fetched history must not corrupt stored history or replay results."""
        svc = make_service()
        svc.create_run("ent-hcopy")
        svc.submit_batch("ent-hcopy", "alice", 0, "A", 0)
        svc.submit_batch("ent-hcopy", "alice", 1, "B", 1)

        history = svc.fetch_history("ent-hcopy")
        history[0]["text"] = "ZZ"
        history.append({"seq": 999, "version": 999, "text": "BAD", "transformed_pos": 0})

        stored = svc.fetch_history("ent-hcopy")
        replayed = svc.replay("ent-hcopy")
        assert [item["seq"] for item in stored] == [1, 2]
        assert "".join(item["text"] for item in stored) == "AB"
        assert replayed["content"] == "AB"
        assert replayed["version"] == 2

    def test_reconnect_returns_defensive_copy(self) -> None:
        """Mutating reconnect results must not corrupt later backlog retrieval."""
        svc = make_service()
        svc.create_run("ent-bcopy")
        svc.submit_batch("ent-bcopy", "alice", 0, "A", 0)
        svc.submit_batch("ent-bcopy", "alice", 1, "B", 1)

        backlog = svc.reconnect("bob", "ent-bcopy", since_seq=0)
        backlog[0]["text"] = "ZZ"
        backlog.pop()

        again = svc.reconnect("carol", "ent-bcopy", since_seq=0)
        assert [item["seq"] for item in again] == [1, 2]
        assert "".join(item["text"] for item in again) == "AB"

    def test_connect_returns_defensive_copy(self) -> None:
        """Mutating connect() backlog results must not corrupt later backlog retrieval."""
        svc = make_service()
        svc.create_run("ent-connect-copy")
        svc.submit_batch("ent-connect-copy", "alice", 0, "A", 0)
        svc.submit_batch("ent-connect-copy", "alice", 1, "B", 1)

        backlog = svc.connect("bob", "ent-connect-copy")
        backlog[0]["text"] = "ZZ"
        backlog.append({"seq": 999, "version": 999, "text": "BAD", "transformed_pos": 0})

        again = svc.connect("carol", "ent-connect-copy")
        assert [item["seq"] for item in again] == [1, 2]
        assert "".join(item["text"] for item in again) == "AB"

    def test_history_valid_detects_missing_required_metadata(self) -> None:
        """history_valid() must fail when a stored record is missing required metadata."""
        svc = make_service()
        svc.create_run("ent-meta")
        svc.submit_batch("ent-meta", "alice", 0, "A", 0)
        svc.submit_batch("ent-meta", "alice", 1, "B", 1)

        svc.store._data["ent-meta"]["history"][0].pop("transformed_pos")
        assert svc.history_valid("ent-meta") is False
