"""Verifier for Ant Colony Architect across both difficulty levels."""

from __future__ import annotations

from typing import Any

import pytest

from common_ant_colony import (
    AntColonyLevel,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_ant_colony_case,
)


def raid_detail(state: dict[str, Any]) -> str:
    """Summarize one run outcome."""
    return (
        f"end={state.get('end_reason', '-')} "
        f"cleared={state.get('raids_cleared', '-')}/{state.get('raids_total', '-')}"
    )


LEVELS = [
    AntColonyLevel(
        level=1,
        minimum_score=2780,
        seed_file="scored_seeds_m1.json",
        report_name="ant_colony_l1",
        ledger_detail=raid_detail,
    ),
    AntColonyLevel(
        level=2,
        minimum_score=5100,
        seed_file="scored_seeds_m2.json",
        report_name="ant_colony_l2",
        ledger_detail=raid_detail,
    ),
]

CASES = [(level, case) for level in LEVELS for case in level.cases()]
ROWS: list[dict[str, Any]] = []


def _case_id(value: Any) -> str:
    """Build readable pytest ids for both level and case parameters."""
    if isinstance(value, AntColonyLevel):
        return f"l{value.level}"
    return str(value["label"])


class TestAntColony:
    """Ant Colony Architect verifier tests across levels 1 and 2."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_report(self) -> None:
        """Print the score bars and the per-case score ledger."""
        bars = ", ".join(f"l{level.level}>={level.minimum_score}" for level in LEVELS)
        print(f"\nant_colony cases={len(CASES)} bars=({bars})")
        yield
        print("\nant_colony_ledger")
        print(ledger_text(ROWS))

    @pytest.mark.parametrize("level", LEVELS, ids=_case_id)
    def test_solver_bundle_present(self, level: AntColonyLevel) -> None:
        """Verify the simulator, package manifest, and each level's solver entrypoint are present."""
        info = assert_solver_bundle(level.level)
        ROWS.append(result_row("bundle", f"l{level.level}", "ok", "-", "-", f"solver={info['solver']}"))

    def test_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("level,case", CASES, ids=_case_id)
    def test_run_score(self, level: AntColonyLevel, case: dict[str, int | str]) -> None:
        """Verify each seeded run clears its level's score bar with status complete."""
        verify_ant_colony_case(level, case, ROWS)
