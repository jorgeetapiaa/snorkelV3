"""Tests for Milestone 3. Run alone: pytest /tests/test_m3.py"""
import concurrent.futures
import sys
sys.path.insert(0, "/app")

from app import make_service


class TestMilestone3:
    """Milestone 3: exact record contract and mutation safety across read APIs."""

    def test_m2_precondition_reconnect_is_exclusive_and_ordered(self) -> None:
        """Milestone 2 behavior must already provide exclusive, ordered reconnect suffixes."""
        svc = make_service()
        svc.create_campaign("campaign-pre")
        for i, text in enumerate(["A", "B", "C"], start=0):
            svc.submit_action("campaign-pre", "alice", i, text, i)
        missing = svc.reconnect("bob", "campaign-pre", since_seq=1)
        assert [item["seq"] for item in missing] == [2, 3]

    def test_fetch_history_records_have_exact_schema(self) -> None:
        """History reads must expose exactly the documented public record fields."""
        svc = make_service()
        svc.create_campaign("campaign-exact-history")
        svc.submit_action("campaign-exact-history", "alice", 0, "A", 0)
        svc.submit_action("campaign-exact-history", "bob", 1, "B", 1)
        history = svc.fetch_history("campaign-exact-history")
        expected = {"seq", "version", "base_version", "pos", "transformed_pos", "text"}
        assert history, "Expected non-empty history"
        for item in history:
            assert set(item.keys()) == expected, f"Expected exact fields {expected}, got {set(item.keys())}"

    def test_connect_and_reconnect_records_have_exact_schema(self) -> None:
        """Backlog reads must expose exactly the documented public record fields."""
        svc = make_service()
        svc.create_campaign("campaign-exact-backlog")
        svc.submit_action("campaign-exact-backlog", "alice", 0, "A", 0)
        svc.submit_action("campaign-exact-backlog", "alice", 1, "B", 1)
        backlog = svc.connect("bob", "campaign-exact-backlog")
        missing = svc.reconnect("carol", "campaign-exact-backlog", since_seq=1)
        expected = {"seq", "version", "base_version", "pos", "transformed_pos", "text"}
        for collection in (backlog, missing):
            assert collection, "Expected non-empty backlog collection"
            for item in collection:
                assert set(item.keys()) == expected, f"Expected exact fields {expected}, got {set(item.keys())}"

    def test_history_and_backlog_are_detached_copies(self) -> None:
        """Mutating returned history or backlog records locally must not alter stored state."""
        svc = make_service()
        svc.create_campaign("campaign-detached")
        svc.submit_action("campaign-detached", "alice", 0, "A", 0)
        svc.submit_action("campaign-detached", "alice", 1, "B", 1)

        history1 = svc.fetch_history("campaign-detached")
        backlog1 = svc.connect("bob", "campaign-detached")
        reconnect1 = svc.reconnect("carol", "campaign-detached", since_seq=0)

        history1[0]["text"] = "CORRUPT-H"
        backlog1[0]["text"] = "CORRUPT-B"
        reconnect1[0]["text"] = "CORRUPT-R"

        history2 = svc.fetch_history("campaign-detached")
        backlog2 = svc.connect("dave", "campaign-detached")
        reconnect2 = svc.reconnect("erin", "campaign-detached", since_seq=0)

        assert "".join(item["text"] for item in history2) == "AB"
        assert "".join(item["text"] for item in backlog2) == "AB"
        assert "".join(item["text"] for item in reconnect2) == "AB"

    def test_reconnect_exactly_matches_history_suffix_contents(self) -> None:
        """Reconnect output must match the corresponding committed history suffix exactly."""
        svc = make_service()
        svc.create_campaign("campaign-suffix")
        svc.submit_action("campaign-suffix", "alice", 0, "AA", 0)
        svc.submit_action("campaign-suffix", "bob", 0, "B", 0)
        svc.submit_action("campaign-suffix", "carol", 3, "C", 2)
        history = svc.fetch_history("campaign-suffix")
        missing = svc.reconnect("dave", "campaign-suffix", since_seq=1)
        assert missing == history[1:]

    def test_parallel_submissions_history_backlog_and_replay_agree(self) -> None:
        """Parallel commits must leave history, backlog, replay, and live state in agreement."""
        svc = make_service()
        svc.create_campaign("campaign-parity")
        ops = [
            ("alice", 0, "A", 0),
            ("bob", 0, "BB", 0),
            ("carol", 0, "C", 0),
        ]

        def submit(op):
            aid, pos, text, bv = op
            return svc.submit_action("campaign-parity", aid, pos, text, bv)

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
            list(ex.map(submit, ops))

        live = svc.fetch_campaign("campaign-parity")
        history = svc.fetch_history("campaign-parity")
        backlog = svc.connect("viewer", "campaign-parity")
        reconnect = svc.reconnect("viewer2", "campaign-parity", since_seq=1)
        replayed = svc.replay_campaign("campaign-parity")

        assert backlog == history
        assert reconnect == history[1:]
        assert replayed == {"content": live["content"], "version": live["version"]}
        assert live["version"] == len(history) == 3


    def test_submit_result_matches_committed_history_record_and_is_detached(self) -> None:
        """Accepted submit results must match the stored committed record and be safe to mutate locally."""
        svc = make_service()
        svc.create_campaign("campaign-submit-detached")
        result = svc.submit_action("campaign-submit-detached", "alice", 0, "A", 0)
        history = svc.fetch_history("campaign-submit-detached")
        backlog = svc.connect("viewer", "campaign-submit-detached")
        expected = [{k: result[k] for k in ("seq", "version", "base_version", "pos", "transformed_pos", "text")}]
        assert history == backlog == expected
        result["text"] = "CORRUPTED"
        assert svc.fetch_history("campaign-submit-detached")[0]["text"] == "A"
        assert svc.connect("viewer2", "campaign-submit-detached")[0]["text"] == "A"

    def test_stale_insert_result_agrees_with_history_backlog_and_live_state(self) -> None:
        """A transformed stale insert result must agree with history, backlog, replay, and live state."""
        svc = make_service()
        svc.create_campaign("campaign-stale-parity")
        svc.submit_action("campaign-stale-parity", "alice", 0, "AA", 0)
        svc.submit_action("campaign-stale-parity", "bob", 2, "B", 1)
        stale = svc.submit_action("campaign-stale-parity", "carol", 1, "C", 0)

        history = svc.fetch_history("campaign-stale-parity")
        backlog = svc.connect("viewer", "campaign-stale-parity")
        live = svc.fetch_campaign("campaign-stale-parity")
        replayed = svc.replay_campaign("campaign-stale-parity")
        stale_view = {k: stale[k] for k in ("seq", "version", "base_version", "pos", "transformed_pos", "text")}

        assert stale_view == history[-1] == backlog[-1]
        assert replayed == {"content": live["content"], "version": live["version"]}
        assert live["version"] == len(history) == 3
