"""Milestone 1 verifier for Battleship Score."""

from __future__ import annotations

from typing import Any

import pytest

from common_battleship_score import (
    BattleshipScoreMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_battleship_score_case,
)


def small_board_detail(ledger: dict[str, Any]) -> str:
    """Summarize milestone 1 board outcome."""
    return (
        f"hits={ledger.get('hits', 0)} "
        f"sinks={ledger.get('sinks', 0)} "
        f"shots={ledger.get('shots_resolved', 0)}"
    )


MILESTONE = BattleshipScoreMilestone(
    level=1,
    minimum_score=3500,
    seed_file="scored_seeds_m1.json",
    report_name="battleship_score_m1",
    ledger_detail=small_board_detail,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


class TestMilestone1:
    """Milestone 1 verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_small_board_report(self) -> None:
        """Print milestone 1 configuration and score ledger."""
        print(f"\n{MILESTONE.report_name} cases={len(CASES)} min_score={MILESTONE.minimum_score}")
        yield
        print(f"\n{MILESTONE.report_name}_ledger")
        print(ledger_text(ROWS))

    def test_m1_solver_bundle_present(self) -> None:
        """Verify the simulator, package manifest, and solver entrypoint are present."""
        info = assert_solver_bundle(MILESTONE.level)
        ROWS.append(result_row("bundle", "-", "ok", "-", "-", f"solver={info['solver']}"))

    def test_m1_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
    def test_m1_small_board_score(self, case: dict[str, int | str]) -> None:
        """Verify the small board clears the milestone 1 score bar."""
        verify_battleship_score_case(MILESTONE, case, ROWS)
