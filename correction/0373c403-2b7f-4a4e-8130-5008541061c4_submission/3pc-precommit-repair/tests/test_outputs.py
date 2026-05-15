# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal


from __future__ import annotations

from pathlib import Path
import importlib.util


SOLUTION = Path("/app/solution.py")


def load_solve():
    spec = importlib.util.spec_from_file_location("sol", SOLUTION)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    assert hasattr(mod, "solve"), "solution.py must define solve(lines) -> str"
    return mod.solve


def test_01_ok_empty():
    """Empty input yields OK."""
    solve = load_solve()
    assert solve([]) == "OK"


def test_02_cutoff_on_malformed():
    """Malformed line hard-cuts: later lines must be ignored."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "X bad", "3 c0 t1 PREPARE p1"]
    assert solve(lines) == "OK"


def test_03_missing_begin_is_bad():
    """Any record before c0 BEGIN makes tx BAD_MISSING_BEGIN."""
    solve = load_solve()
    lines = ["1 p1 t1 VOTE yes", "2 c0 t1 BEGIN", "3 c0 t1 PREPARE p1"]
    assert solve(lines) == "BAD t1 BAD_MISSING_BEGIN"


def test_04_precommit_requires_all_yes():
    """PRE-COMMIT without all YES votes => BAD_PROTOCOL."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1,p2", "3 p1 t1 VOTE yes", "4 c0 t1 PRE-COMMIT"]
    assert solve(lines) == "BAD t1 BAD_PROTOCOL"


def test_05_precommit_after_no_vote_is_bad():
    """PRE-COMMIT after any NO vote => BAD_ORDER."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1,p2", "3 p1 t1 VOTE yes", "4 p2 t1 VOTE no", "5 c0 t1 PRE-COMMIT"]
    assert solve(lines) == "BAD t1 BAD_ORDER"


def test_06_decide_commit_requires_all_ack_precommit():
    """DECIDE commit without all ACK-PRECOMMIT => BAD_PROTOCOL."""
    solve = load_solve()
    lines = [
        "1 c0 t1 BEGIN",
        "2 c0 t1 PREPARE p1,p2",
        "3 p1 t1 VOTE yes",
        "4 p2 t1 VOTE yes",
        "5 c0 t1 PRE-COMMIT",
        "6 p1 t1 ACK-PRECOMMIT",
        "7 c0 t1 DECIDE commit"
    ]
    assert solve(lines) == "BAD t1 BAD_PROTOCOL"


def test_07_decide_before_precommit_is_bad_order():
    """DECIDE before PRE-COMMIT is an irreparable order violation."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1", "3 p1 t1 VOTE yes", "4 c0 t1 DECIDE commit"]
    assert solve(lines) == "BAD t1 BAD_ORDER"


def test_08_ack_precommit_before_precommit_is_bad_order():
    """ACK-PRECOMMIT before PRE-COMMIT is an irreparable order violation."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1", "3 p1 t1 VOTE yes", "4 p1 t1 ACK-PRECOMMIT"]
    assert solve(lines) == "BAD t1 BAD_ORDER"


def test_09_conflicting_vote_is_bad_conflict():
    """Contradictory vote duplicates => BAD_CONFLICT."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1", "3 p1 t1 VOTE yes", "4 p1 t1 VOTE no"]
    assert solve(lines) == "BAD t1 BAD_CONFLICT"


def test_10_repair_missing_precommit_and_ack_precommit():
    """Missing PRE-COMMIT and ACK-PRECOMMIT repaired correctly."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1,p2", "3 p1 t1 VOTE yes", "4 p2 t1 VOTE yes"]
    expected = "\n".join(
        [
            "INS t1 PRE-COMMIT",
            "INS t1 ACK-PRECOMMIT p1",
            "INS t1 ACK-PRECOMMIT p2",
            "INS t1 DECIDE abort",
            "INS t1 ACK abort p1",
            "INS t1 ACK abort p2",
            "INS t1 END",
        ]
    )
    assert solve(lines) == expected


def test_11_repair_complete_3pc_flow():
    """Complete 3PC flow with all repairs."""
    solve = load_solve()
    lines = [
        "1 c0 t1 BEGIN",
        "2 c0 t1 PREPARE p1,p2",
        "3 p1 t1 VOTE yes",
        "4 p2 t1 VOTE yes",
        "5 c0 t1 PRE-COMMIT",
        "6 p1 t1 ACK-PRECOMMIT",
        # Missing: p2 ACK-PRECOMMIT, DECIDE, ACKs, END
    ]
    expected = "\n".join(
        [
            "INS t1 ACK-PRECOMMIT p2",
            "INS t1 DECIDE abort",
            "INS t1 ACK abort p1",
            "INS t1 ACK abort p2",
            "INS t1 END",
        ]
    )
    assert solve(lines) == expected


def test_12_exact_duplicates_allowed():
    """Exact duplicate records are allowed and must not cause BAD."""
    solve = load_solve()
    lines = [
        "1 c0 t1 BEGIN",
        "1 c0 t1 BEGIN",
        "2 c0 t1 PREPARE p1",
        "2 c0 t1 PREPARE p1",
        "3 p1 t1 VOTE yes",
        "3 p1 t1 VOTE yes",
        "4 c0 t1 PRE-COMMIT",
        "4 c0 t1 PRE-COMMIT",
    ]
    expected = "\n".join(
        [
            "INS t1 ACK-PRECOMMIT p1",
            "INS t1 DECIDE abort",
            "INS t1 ACK abort p1",
            "INS t1 END",
        ]
    )
    assert solve(lines) == expected


def test_13_no_vote_no_precommit_repair():
    """Transaction with no votes should not get PRE-COMMIT repair."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1,p2"]
    assert solve(lines) == "INS t1 END"


def test_14_mixed_votes_no_precommit():
    """Transaction with mixed votes should not get PRE-COMMIT repair."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1,p2", "3 p1 t1 VOTE yes", "4 p2 t1 VOTE no"]
    assert solve(lines) == "INS t1 END"


def test_15_multiple_transactions_interleaved():
    """Interleaving must not affect per-tx correctness; output must be canonical."""
    solve = load_solve()
    lines = [
        "1 c0 a1 BEGIN",
        "2 c0 b2 BEGIN",
        "3 c0 a1 PREPARE p1,p2",
        "4 p1 a1 VOTE yes",
        "5 c0 b2 PREPARE p3",
        "6 p3 b2 VOTE yes",
        "7 c0 b2 PRE-COMMIT",
        "8 p3 b2 ACK-PRECOMMIT",
        "9 c0 b2 DECIDE commit",
        "10 p3 b2 ACK commit",
        "11 c0 b2 END",
        # a1 is missing p2's vote, so only END is repairable.
    ]
    assert solve(lines) == "INS a1 END"


def test_16_canonical_sorting_for_bad_and_repairs():
    """BAD lines precede repairs, and participants sort lexicographically."""
    solve = load_solve()
    lines = [
        "1 c0 z9 BEGIN",
        "2 c0 z9 PREPARE p2,p10",
        "3 p2 z9 VOTE yes",
        "4 p10 z9 VOTE yes",
        "5 c0 a1 BEGIN",
        "6 c0 a1 PREPARE p1",
        "7 c0 a1 PRE-COMMIT",
    ]
    expected = "\n".join(
        [
            "BAD a1 BAD_PROTOCOL",
            "INS z9 PRE-COMMIT",
            "INS z9 ACK-PRECOMMIT p10",
            "INS z9 ACK-PRECOMMIT p2",
            "INS z9 DECIDE abort",
            "INS z9 ACK abort p10",
            "INS z9 ACK abort p2",
            "INS z9 END",
        ]
    )
    assert solve(lines) == expected


def test_17_role_violation_is_bad_role():
    """Coordinator participant-only operations are role violations."""
    solve = load_solve()
    lines = ["1 c0 t1 BEGIN", "2 c0 t1 PREPARE p1", "3 c0 t1 VOTE yes"]
    assert solve(lines) == "BAD t1 BAD_ROLE"


def test_18_complete_commit_flow_is_ok():
    """A fully completed commit flow needs no repair."""
    solve = load_solve()
    lines = [
        "1 c0 t1 BEGIN",
        "2 c0 t1 PREPARE p1,p2",
        "3 p1 t1 VOTE yes",
        "4 p2 t1 VOTE yes",
        "5 c0 t1 PRE-COMMIT",
        "6 p1 t1 ACK-PRECOMMIT",
        "7 p2 t1 ACK-PRECOMMIT",
        "8 c0 t1 DECIDE commit",
        "9 p1 t1 ACK commit",
        "10 p2 t1 ACK commit",
        "11 c0 t1 END",
    ]
    assert solve(lines) == "OK"


def test_19_conflicting_decide_is_bad_conflict():
    """A second non-identical DECIDE is a conflict."""
    solve = load_solve()
    lines = [
        "1 c0 t1 BEGIN",
        "2 c0 t1 PREPARE p1",
        "3 p1 t1 VOTE yes",
        "4 c0 t1 PRE-COMMIT",
        "5 p1 t1 ACK-PRECOMMIT",
        "6 c0 t1 DECIDE commit",
        "7 c0 t1 DECIDE abort",
    ]
    assert solve(lines) == "BAD t1 BAD_CONFLICT"


def test_20_ack_decision_mismatch_is_bad_order():
    """Participant ACK decision must match the coordinator decision."""
    solve = load_solve()
    lines = [
        "1 c0 t1 BEGIN",
        "2 c0 t1 PREPARE p1",
        "3 p1 t1 VOTE yes",
        "4 c0 t1 PRE-COMMIT",
        "5 p1 t1 ACK-PRECOMMIT",
        "6 c0 t1 DECIDE commit",
        "7 p1 t1 ACK abort",
    ]
    assert solve(lines) == "BAD t1 BAD_ORDER"
