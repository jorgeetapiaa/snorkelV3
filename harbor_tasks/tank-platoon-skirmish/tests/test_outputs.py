"""Verifier for Tank Platoon Skirmish across both difficulty levels."""

from __future__ import annotations

from typing import Any

import pytest

from common_tank_platoon import (
    TankPlatoonLevel,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_tank_platoon_case,
)


def skirmish_detail(state: dict[str, Any]) -> str:
    """Summarize one skirmish's run outcome."""
    return (
        f"end={state.get('end_reason', '-')} "
        f"defeated={state.get('defeated', '-')}/{state.get('engagements_total', '-')}"
    )


LEVELS = [
    TankPlatoonLevel(
        level=1,
        minimum_score=1600,
        seed_file="scored_seeds_m1.json",
        report_name="tank_platoon_l1",
        ledger_detail=skirmish_detail,
    ),
    TankPlatoonLevel(
        level=2,
        minimum_score=2900,
        seed_file="scored_seeds_m2.json",
        report_name="tank_platoon_l2",
        ledger_detail=skirmish_detail,
    ),
]

CASES = [(level, case) for level in LEVELS for case in level.cases()]
ROWS: list[dict[str, Any]] = []


def _case_id(value: Any) -> str:
    """Build readable pytest ids for both level and case parameters."""
    if isinstance(value, TankPlatoonLevel):
        return f"l{value.level}"
    return str(value["label"])


class TestTankPlatoon:
    """Tank Platoon verifier tests across levels 1 and 2."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_report(self) -> None:
        """Print the score bars and the per-case score ledger."""
        bars = ", ".join(f"l{level.level}>={level.minimum_score}" for level in LEVELS)
        print(f"\ntank_platoon cases={len(CASES)} bars=({bars})")
        yield
        print("\ntank_platoon_ledger")
        print(ledger_text(ROWS))

    @pytest.mark.parametrize("level", LEVELS, ids=_case_id)
    def test_solver_bundle_present(self, level: TankPlatoonLevel) -> None:
        """Verify the simulator, package manifest, and each level's solver entrypoint are present."""
        info = assert_solver_bundle(level.level)
        ROWS.append(result_row("bundle", f"l{level.level}", "ok", "-", "-", f"solver={info['solver']}"))

    def test_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("level,case", CASES, ids=_case_id)
    def test_skirmish_score(self, level: TankPlatoonLevel, case: dict[str, int | str]) -> None:
        """Verify each seeded skirmish clears its level's score bar with status complete."""
        verify_tank_platoon_case(level, case, ROWS)
