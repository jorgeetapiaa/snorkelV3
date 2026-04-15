"""Tests for Milestone 2. Run alone: pytest /tests/test_m2.py"""
import sys
sys.path.insert(0, "/app")

from app import make_service


class TestMilestone2:
    """Milestone 2: persistence, history integrity, and realtime delivery."""

    def test_m1_precondition_rejected_edits_do_not_mutate_campaign(self) -> None:
        """Milestone 1 behavior must already reject invalid edits without mutating state."""
        svc = make_service()
        svc.create_campaign("campaign-m2-pre")
        try:
            svc.submit_action("campaign-m2-pre", "alice", -1, "A", 0)
        except ValueError:
            pass
        else:
            raise AssertionError("Expected invalid edit to raise ValueError")
        assert svc.fetch_campaign("campaign-m2-pre") == {"content": "", "version": 0}
        assert svc.fetch_history("campaign-m2-pre") == []

    def test_version_equals_history_length(self) -> None:
        """After every accepted edit, version must equal len(history)."""
        svc = make_service()
        svc.create_campaign("campaign-ver")
        for i, text in enumerate(["A", "B", "C"], start=1):
            svc.submit_action("campaign-ver", "alice", i - 1, text, i - 1)
            doc = svc.fetch_campaign("campaign-ver")
            history = svc.fetch_history("campaign-ver")
            assert doc["version"] == len(history) == i, (
                f"After edit {i}: version={doc['version']}, len(history)={len(history)}"
            )

    def test_history_version_sequence_is_contiguous(self) -> None:
        """History entries must carry version numbers 1, 2, 3, ... in order."""
        svc = make_service()
        svc.create_campaign("campaign-hist")
        svc.submit_action("campaign-hist", "alice", 0, "A", 0)
        svc.submit_action("campaign-hist", "alice", 1, "B", 1)
        svc.submit_action("campaign-hist", "alice", 2, "C", 2)
        history = svc.fetch_history("campaign-hist")
        assert [item["version"] for item in history] == [1, 2, 3]
        assert svc.history_valid("campaign-hist") is True

    def test_replay_content_matches_live(self) -> None:
        """Replaying stored history must produce the same content as the live document."""
        svc = make_service()
        svc.create_campaign("campaign-rep")
        svc.submit_action("campaign-rep", "alice", 0, "A", 0)
        svc.submit_action("campaign-rep", "alice", 1, "B", 1)
        svc.submit_action("campaign-rep", "alice", 2, "C", 2)
        live = svc.fetch_campaign("campaign-rep")
        replayed = svc.replay_campaign("campaign-rep")
        assert replayed["content"] == live["content"] == "ABC"

    def test_replay_version_matches_live(self) -> None:
        """Replaying stored history must produce the same version as the live document."""
        svc = make_service()
        svc.create_campaign("campaign-repv")
        svc.submit_action("campaign-repv", "alice", 0, "A", 0)
        svc.submit_action("campaign-repv", "alice", 1, "B", 1)
        live = svc.fetch_campaign("campaign-repv")
        replayed = svc.replay_campaign("campaign-repv")
        assert replayed["version"] == live["version"] == 2

    def test_reconnect_since_seq_is_exclusive(self) -> None:
        """reconnect(since_seq=N) must return only operations with seq > N."""
        svc = make_service()
        svc.create_campaign("campaign-recon")
        svc.connect("alice", "campaign-recon")
        svc.submit_action("campaign-recon", "alice", 0, "A", 0)
        svc.submit_action("campaign-recon", "alice", 1, "B", 1)
        svc.submit_action("campaign-recon", "alice", 2, "C", 2)
        svc.submit_action("campaign-recon", "alice", 3, "D", 3)
        missing = svc.reconnect("bob", "campaign-recon", since_seq=2)
        assert [item["seq"] for item in missing] == [3, 4]
        assert "".join(item["text"] for item in missing) == "CD"

    def test_reconnect_returns_ascending_order(self) -> None:
        """Operations returned by reconnect must be in ascending sequence order."""
        svc = make_service()
        svc.create_campaign("campaign-asc")
        svc.submit_action("campaign-asc", "alice", 0, "A", 0)
        svc.submit_action("campaign-asc", "alice", 1, "B", 1)
        svc.submit_action("campaign-asc", "alice", 2, "C", 2)
        ops = svc.reconnect("bob", "campaign-asc", since_seq=0)
        seqs = [item["seq"] for item in ops]
        assert seqs == sorted(seqs), f"Expected ascending seqs, got {seqs}"

    def test_connect_returns_full_backlog(self) -> None:
        """A fresh connect() must return the complete backlog including seq=1."""
        svc = make_service()
        svc.create_campaign("campaign-full")
        svc.submit_action("campaign-full", "alice", 0, "A", 0)
        svc.submit_action("campaign-full", "alice", 1, "B", 1)
        svc.submit_action("campaign-full", "alice", 2, "C", 2)
        backlog = svc.connect("bob", "campaign-full")
        assert [item["seq"] for item in backlog] == [1, 2, 3]
        assert "".join(item["text"] for item in backlog) == "ABC"


    def test_fetch_history_records_include_full_schema(self) -> None:
        """fetch_history() records must expose the documented record schema."""
        svc = make_service()
        svc.create_campaign("campaign-schema")
        svc.submit_action("campaign-schema", "alice", 0, "A", 0)
        svc.submit_action("campaign-schema", "bob", 1, "B", 1)
        history = svc.fetch_history("campaign-schema")
        required = {"seq", "version", "base_version", "pos", "transformed_pos", "text"}
        assert history, "Expected non-empty history"
        for item in history:
            assert required.issubset(item.keys()), f"Missing schema keys from history item: {item}"

    def test_connect_and_reconnect_records_include_full_schema(self) -> None:
        """Backlog records returned to clients must expose the documented record schema."""
        svc = make_service()
        svc.create_campaign("campaign-backlog-schema")
        svc.submit_action("campaign-backlog-schema", "alice", 0, "A", 0)
        svc.submit_action("campaign-backlog-schema", "alice", 1, "B", 1)
        backlog = svc.connect("bob", "campaign-backlog-schema")
        missing = svc.reconnect("carol", "campaign-backlog-schema", since_seq=1)
        required = {"seq", "version", "base_version", "pos", "transformed_pos", "text"}
        for collection in (backlog, missing):
            assert collection, "Expected non-empty backlog collection"
            for item in collection:
                assert required.issubset(item.keys()), f"Missing schema keys from backlog item: {item}"
