"""Tests for Milestone 4. Run alone: pytest /tests/test_m4.py"""
import concurrent.futures
import sys
sys.path.insert(0, "/app")

from app import make_service


class TestMilestone4:
    """Milestone 4: stale-edit consistency across submit, history, backlog, and replay."""

    def test_m3_precondition_history_records_have_exact_schema(self) -> None:
        """Milestone 3 behavior must already provide the exact public record schema."""
        svc = make_service()
        svc.create_campaign("campaign-m4-pre")
        svc.submit_action("campaign-m4-pre", "alice", 0, "A", 0)
        item = svc.fetch_history("campaign-m4-pre")[0]
        assert set(item.keys()) == {"seq", "version", "base_version", "pos", "transformed_pos", "text"}

    def test_stale_middle_insert_chain_keeps_all_views_in_sync(self) -> None:
        """A chain of stale-base inserts must keep submit results, history, backlog, and replay in sync."""
        svc = make_service()
        cid = "campaign-stale-chain"
        svc.create_campaign(cid)

        r1 = svc.submit_action(cid, "alice", 0, "A", 0)
        r2 = svc.submit_action(cid, "bob", 1, "B", 1)
        r3 = svc.submit_action(cid, "carol", 1, "X", 1)
        r4 = svc.submit_action(cid, "dave", 1, "YY", 1)

        history = svc.fetch_history(cid)
        backlog = svc.connect("viewer", cid)
        suffix = svc.reconnect("viewer2", cid, since_seq=1)
        live = svc.fetch_campaign(cid)
        replayed = svc.replay_campaign(cid)

        assert [r["transformed_pos"] for r in (r1, r2, r3, r4)] == [0, 1, 2, 3]
        assert [item["seq"] for item in history] == [1, 2, 3, 4]
        assert [item["version"] for item in history] == [1, 2, 3, 4]
        assert [item["base_version"] for item in history] == [0, 1, 1, 1]
        assert [item["pos"] for item in history] == [0, 1, 1, 1]
        assert [item["transformed_pos"] for item in history] == [0, 1, 2, 3]
        assert "".join(item["text"] for item in history) == "ABXYY"
        assert backlog == history
        assert suffix == history[1:]
        assert live["content"] == replayed["content"] == "ABXYY"
        assert live["version"] == replayed["version"] == 4


    def test_submit_result_has_exact_public_schema_even_for_stale_commit(self) -> None:
        """submit_action() results must expose only the documented public fields, even for stale transformed commits."""
        svc = make_service()
        cid = "campaign-submit-exact-stale"
        svc.create_campaign(cid)

        svc.submit_action(cid, "alice", 0, "A", 0)
        svc.submit_action(cid, "bob", 1, "B", 1)
        stale = svc.submit_action(cid, "carol", 1, "X", 1)

        expected = {"seq", "version", "base_version", "pos", "transformed_pos", "text"}
        assert set(stale.keys()) == expected
        assert stale == svc.fetch_history(cid)[-1] == svc.connect("viewer-submit-exact", cid)[-1]

    def test_parallel_same_position_results_match_committed_history_records(self) -> None:
        """Parallel same-position submit results must match the committed history records exactly."""
        svc = make_service()
        cid = "campaign-submit-parity"
        svc.create_campaign(cid)
        ops = [
            ("alice", 0, "A", 0),
            ("bob", 0, "BB", 0),
            ("carol", 0, "C", 0),
        ]

        def submit(op):
            aid, pos, text, bv = op
            return svc.submit_action(cid, aid, pos, text, bv)

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
            results = list(ex.map(submit, ops))

        history = svc.fetch_history(cid)
        ordered_results = sorted(results, key=lambda item: item["seq"])
        assert [
            {k: r[k] for k in ("seq", "version", "base_version", "pos", "transformed_pos", "text")}
            for r in ordered_results
        ] == history
        assert svc.connect("viewer", cid) == history
        assert svc.reconnect("viewer2", cid, since_seq=1) == history[1:]

    def test_mutating_old_reads_does_not_poison_later_stale_commit_views(self) -> None:
        """Earlier local mutations of returned reads must not corrupt later stale commits or reads."""
        svc = make_service()
        cid = "campaign-mutation-after-read"
        svc.create_campaign(cid)
        svc.submit_action(cid, "alice", 0, "A", 0)
        svc.submit_action(cid, "bob", 1, "B", 1)

        history1 = svc.fetch_history(cid)
        backlog1 = svc.connect("viewer", cid)
        suffix1 = svc.reconnect("viewer2", cid, since_seq=0)
        history1[0]["text"] = "CORRUPT-H"
        backlog1[1]["text"] = "CORRUPT-B"
        suffix1[0]["text"] = "CORRUPT-S"

        svc.submit_action(cid, "carol", 1, "X", 1)

        history2 = svc.fetch_history(cid)
        backlog2 = svc.connect("viewer3", cid)
        suffix2 = svc.reconnect("viewer4", cid, since_seq=2)
        replayed = svc.replay_campaign(cid)
        live = svc.fetch_campaign(cid)

        assert history2 == backlog2
        assert suffix2 == history2[2:]
        assert [item["text"] for item in history2] == ["A", "B", "X"]
        assert [item["transformed_pos"] for item in history2] == [0, 1, 2]
        assert replayed == {"content": "ABX", "version": 3}
        assert live["content"] == "ABX"
        assert live["version"] == 3
