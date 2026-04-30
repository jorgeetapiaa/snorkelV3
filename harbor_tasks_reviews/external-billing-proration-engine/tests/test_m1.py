"""Tests for Milestone 1. Run alone: pytest /tests/test_m1.py"""
import hashlib
import pathlib
import sys
sys.path.insert(0, "/app")

from app import make_service


class TestMilestone1:
    """Milestone 1: input validation."""

    def test_app_py_not_modified(self) -> None:
        """Public API entrypoint must remain byte-for-byte identical to the original."""
        current = pathlib.Path("/app/app.py").read_bytes()
        expected_hash = "2b8d297ab310b2bac8a6dd00140851a8c694ca4faac6cf5c60963cde122a3132"
        assert hashlib.sha256(current).hexdigest() == expected_hash

    def test_boolean_inputs_are_rejected(self) -> None:
        """Verify True/False are rejected for amount and base_version even though bool is a subclass of int."""
        svc = make_service()
        svc.create_account("acc-bool")
        for amount, bv in [(True, 0), (False, 0), (19.99, True), (19.99, False)]:
            raised = False
            try:
                svc.submit_charge("acc-bool", "actor-a", amount, "monthly-pro", bv)
            except ValueError:
                raised = True
            assert raised, f"Expected ValueError for amount={amount!r} bv={bv!r}"

    def test_negative_amount_is_rejected(self) -> None:
        """A negative amount must raise ValueError."""
        svc = make_service()
        svc.create_account("acc-neg")
        raised = False
        try:
            svc.submit_charge("acc-neg", "actor-a", -5.0, "monthly-pro", 0)
        except ValueError:
            raised = True
        assert raised

    def test_invalid_base_version_is_rejected(self) -> None:
        """A base_version below zero or above the current version must raise ValueError."""
        svc = make_service()
        svc.create_account("acc-bv")
        for bad_bv in [-1, 2]:
            raised = False
            try:
                svc.submit_charge("acc-bv", "actor-a", 19.99, "monthly-pro", bad_bv)
            except ValueError:
                raised = True
            assert raised, f"Expected ValueError for base_version={bad_bv}"

    def test_empty_description_is_rejected(self) -> None:
        """An empty description must raise ValueError."""
        svc = make_service()
        svc.create_account("acc-empty-desc")
        raised = False
        try:
            svc.submit_charge("acc-empty-desc", "actor-a", 19.99, "", 0)
        except ValueError:
            raised = True
        assert raised, "Expected ValueError for empty description"

    def test_rejected_op_leaves_state_unchanged(self) -> None:
        """Rejected charges must not mutate account state or consume a sequence number."""
        svc = make_service()
        svc.create_account("acc-seq")
        before = svc.fetch_account("acc-seq")
        for amount, s, bv in [(-5.0, "monthly-pro", 0), (19.99, "", 0), (True, "monthly-pro", 0), (19.99, "monthly-pro", -1)]:
            try:
                svc.submit_charge("acc-seq", "actor-a", amount, s, bv)
            except ValueError:
                pass
        after = svc.fetch_account("acc-seq")
        assert before == after
        assert svc.fetch_history("acc-seq") == []
        valid = svc.submit_charge("acc-seq", "actor-a", 19.99, "monthly-pro", 0)
        assert valid["seq"] == 1

    def test_rejected_charge_must_not_appear_in_history(self) -> None:
        """After interleaved valid and rejected charges, history must contain only the valid entries."""
        svc = make_service()
        svc.create_account("acc-no-ghost")
        svc.submit_charge("acc-no-ghost", "actor-a", 19.99, "monthly-pro", 0)
        try:
            svc.submit_charge("acc-no-ghost", "actor-a", -5.0, "monthly-pro", 1)
        except ValueError:
            pass
        svc.submit_charge("acc-no-ghost", "actor-a", 29.99, "upgrade", 1)
        history = svc.fetch_history("acc-no-ghost")
        assert len(history) == 2, "rejected charge must not appear in history"
        assert all(h["amount"] > 0 for h in history)

    def test_valid_op_succeeds(self) -> None:
        """A valid charge must be accepted and increment the document version."""
        svc = make_service()
        svc.create_account("acc-ok")
        svc.submit_charge("acc-ok", "actor-a", 19.99, "monthly-pro", 0)
        svc.submit_charge("acc-ok", "actor-b", 20.99, "val-2", 1)
        doc = svc.fetch_account("acc-ok")
        assert doc["version"] == 2

