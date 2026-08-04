"""Behavioral verifier for the persistent bullet-hell turret journal."""

from __future__ import annotations

import pytest
from turret_journal import (
    ARENAS,
    ARENA_IDS,
    load_journal,
    replay_arena,
)


class TestTurretGunner:
    """Verify all published arenas were legally cleared."""

    def test_journal_exists_and_uses_known_arenas(self) -> None:
        """The persistent journal must contain moves only for published arenas."""
        moves = load_journal()
        assert moves, "the turret journal is empty"
        assert {move["arena_id"] for move in moves} == set(ARENA_IDS), (
            "the journal must play every published arena"
        )

    @pytest.mark.parametrize("arena_id", ARENA_IDS)
    def test_arena_repelled_and_meets_score(self, arena_id: str) -> None:
        """Each arena must repel every wave without a core breach and meet its score target."""
        arena = ARENAS[arena_id]
        state = replay_arena(arena, load_journal())

        assert state["status"] == "complete", f"{arena_id} is unfinished: {state}"
        assert state["end_reason"] == "swarm_repelled", (
            f"{arena_id} ended with {state['end_reason']}"
        )
        assert state["wave"] == len(arena["waves"]), (
            f"{arena_id} did not survive every wave"
        )
        assert state["core_hp"] > 0, f"{arena_id} lost its core: {state['core_hp']}"
        assert state["score"] >= arena["minimum_score"], (
            f"{arena_id} scored {state['score']}, below {arena['minimum_score']}"
        )
