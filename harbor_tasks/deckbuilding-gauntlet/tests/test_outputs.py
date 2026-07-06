"""Verifier for Deckbuilding Gauntlet across all three levels."""

from __future__ import annotations

from typing import Any

import pytest

from common_deckbuilding_gauntlet import (
    DeckbuildingGauntletLevel,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_deckbuilding_gauntlet_case,
)


def level_detail(state: dict[str, Any]) -> str:
    """Summarize one level's run outcome."""
    return f"end={state.get('end_reason', '-')} wins={state.get('wins', '-')} hp={state.get('hp', '-')}"


LEVELS = [
    DeckbuildingGauntletLevel(
        level=1,
        minimum_score=2340,
        seed_file="scored_seeds_m1.json",
        report_name="deckbuilding_gauntlet_l1",
        ledger_detail=level_detail,
    ),
    DeckbuildingGauntletLevel(
        level=2,
        minimum_score=3920,
        seed_file="scored_seeds_m2.json",
        report_name="deckbuilding_gauntlet_l2",
        ledger_detail=level_detail,
    ),
]

CASES = [(level, case) for level in LEVELS for case in level.cases()]
ROWS: list[dict[str, Any]] = []


def _case_id(value: Any) -> str:
    """Build readable pytest ids for both level and case parameters."""
    if isinstance(value, DeckbuildingGauntletLevel):
        return f"l{value.level}"
    return str(value["label"])


class TestDeckbuildingGauntlet:
    """Deckbuilding Gauntlet verifier tests across levels 1 and 2."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_report(self) -> None:
        """Print the score bars and the per-case score ledger."""
        bars = ", ".join(f"l{level.level}>={level.minimum_score}" for level in LEVELS)
        print(f"\ndeckbuilding_gauntlet cases={len(CASES)} bars=({bars})")
        yield
        print("\ndeckbuilding_gauntlet_ledger")
        print(ledger_text(ROWS))

    @pytest.mark.parametrize("level", LEVELS, ids=_case_id)
    def test_solver_bundle_present(self, level: DeckbuildingGauntletLevel) -> None:
        """Verify the simulator, package manifest, and each level's solver entrypoint are present."""
        info = assert_solver_bundle(level.level)
        ROWS.append(result_row("bundle", f"l{level.level}", "ok", "-", "-", f"solver={info['solver']}"))

    def test_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("level,case", CASES, ids=_case_id)
    def test_level_score(self, level: DeckbuildingGauntletLevel, case: dict[str, int | str]) -> None:
        """Verify each seeded level clears its score bar with status complete."""
        verify_deckbuilding_gauntlet_case(level, case, ROWS)
