"""Tests for Milestone 2. Run alone: pytest /tests/test_m2.py"""
import sys
sys.path.insert(0, "/app")

from app import make_service


class TestMilestone2:
    """Milestone 2: persistence, history integrity, and event delivery."""

    def test_version_equals_history_length(self) -> None:
        """After every accepted charge, version must equal the total number of history entries."""
        svc = make_service()
        svc.create_account("acc-ver")
        svc.submit_charge("acc-ver", "actor-a", 19.99, "v1", 0)
        svc.submit_charge("acc-ver", "actor-a", 39.98, "v2", 0)
        svc.submit_charge("acc-ver", "actor-a", 59.97, "v3", 1)
        doc = svc.fetch_account("acc-ver")
        history = svc.fetch_history("acc-ver")
        assert doc["version"] == len(history) == 3

    def test_history_version_sequence_is_contiguous(self) -> None:
        """History entries must carry version numbers 1, 2, 3, ... in strictly ascending order."""
        svc = make_service()
        svc.create_account("acc-hist")
        svc.submit_charge("acc-hist", "actor-a", 19.99, "v1", 0)
        svc.submit_charge("acc-hist", "actor-b", 39.98, "v2", 0)
        svc.submit_charge("acc-hist", "actor-c", 59.97, "v3", 1)
        history = svc.fetch_history("acc-hist")
        assert [item["version"] for item in history] == [1, 2, 3]
        assert svc.history_valid("acc-hist") is True

    def test_replay_matches_live(self) -> None:
        """Rebuilding state from stored history must reconstruct the exact same balance as the live account."""
        svc = make_service()
        svc.create_account("acc-rep")
        svc.submit_charge("acc-rep", "actor-a", 19.99, "v1", 0)
        svc.submit_charge("acc-rep", "actor-b", 39.98, "v2", 0)
        svc.submit_charge("acc-rep", "actor-c", 59.97, "v3", 1)
        live = svc.fetch_account("acc-rep")
        replayed = svc.replay_account("acc-rep")
        assert replayed["balance"] == live["balance"]

    def test_replay_version_matches_live(self) -> None:
        """Rebuilding state from stored history must reconstruct the exact same version as the live account."""
        svc = make_service()
        svc.create_account("acc-repv")
        svc.submit_charge("acc-repv", "actor-a", 19.99, "v1", 0)
        svc.submit_charge("acc-repv", "actor-b", 39.98, "v2", 0)
        live = svc.fetch_account("acc-repv")
        replayed = svc.replay_account("acc-repv")
        assert replayed["version"] == live["version"] == 2

    def test_reconnect_since_seq_is_exclusive(self) -> None:
        """reconnect(since_seq=N) must return only operations with seq > N."""
        svc = make_service()
        svc.create_account("acc-recon")
        svc.submit_charge("acc-recon", "actor-a", 19.99, "v1", 0)
        svc.submit_charge("acc-recon", "actor-a", 39.98, "v2", 1)
        svc.submit_charge("acc-recon", "actor-a", 59.97, "v3", 2)
        svc.submit_charge("acc-recon", "actor-a", 79.96, "v4", 3)
        missing = svc.reconnect("actor-x", "acc-recon", since_seq=2)
        assert [item["seq"] for item in missing] == [3, 4]

    def test_reconnect_returns_ascending_order(self) -> None:
        """Operations returned by reconnect must be in ascending sequence order."""
        svc = make_service()
        svc.create_account("acc-asc")
        svc.submit_charge("acc-asc", "actor-a", 19.99, "v1", 0)
        svc.submit_charge("acc-asc", "actor-a", 39.98, "v2", 1)
        svc.submit_charge("acc-asc", "actor-a", 59.97, "v3", 2)
        ops = svc.reconnect("actor-x", "acc-asc", since_seq=0)
        seqs = [item["seq"] for item in ops]
        assert seqs == sorted(seqs)

    def test_connect_returns_full_backlog(self) -> None:
        """A fresh connect() must return the complete operation backlog including seq=1."""
        svc = make_service()
        svc.create_account("acc-full")
        svc.submit_charge("acc-full", "actor-a", 19.99, "v1", 0)
        svc.submit_charge("acc-full", "actor-a", 39.98, "v2", 1)
        svc.submit_charge("acc-full", "actor-a", 59.97, "v3", 2)
        backlog = svc.connect("actor-x", "acc-full")
        assert [item["seq"] for item in backlog] == [1, 2, 3]

    def test_reconnect_must_not_include_boundary_operation(self) -> None:
        """reconnect(since_seq=N) must not return the operation at seq=N."""
        svc = make_service()
        svc.create_account("acc-boundary")
        svc.submit_charge("acc-boundary", "actor-a", 10.0, "v1", 0)
        svc.submit_charge("acc-boundary", "actor-a", 20.0, "v2", 1)
        svc.submit_charge("acc-boundary", "actor-a", 30.0, "v3", 2)
        ops = svc.reconnect("actor-x", "acc-boundary", since_seq=1)
        returned_seqs = [item["seq"] for item in ops]
        assert 1 not in returned_seqs, "since_seq is an exclusive lower bound; seq at since_seq must not be returned"

    def test_version_must_not_depend_on_base_version(self) -> None:
        """Account version must be derived from history length, not from base_version."""
        svc = make_service()
        svc.create_account("acc-bvindep")
        svc.submit_charge("acc-bvindep", "actor-a", 10.0, "v1", 0)
        svc.submit_charge("acc-bvindep", "actor-a", 20.0, "v2", 0)
        svc.submit_charge("acc-bvindep", "actor-a", 30.0, "v3", 0)
        doc = svc.fetch_account("acc-bvindep")
        assert doc["version"] == 3, "version must not equal base_version + 1"
        history = svc.fetch_history("acc-bvindep")
        assert [h["version"] for h in history] == [1, 2, 3], "history versions must not all be base_version + 1"

