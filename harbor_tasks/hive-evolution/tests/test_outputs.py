"""Verifier for Hive Evolution across both difficulty levels."""

from __future__ import annotations

from typing import Any

import pytest

from common_hive_evolution import (
    HiveEvolutionLevel,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_hive_evolution_case,
)


def wave_detail(state: dict[str, Any]) -> str:
    """Summarize one campaign's run outcome."""
    return (
        f"end={state.get('end_reason', '-')} "
        f"cleared={state.get('waves_cleared', '-')}/{state.get('waves_total', '-')}"
    )


LEVELS = [
    HiveEvolutionLevel(
        level=1,
        minimum_score=2780,
        seed_file="scored_seeds_m1.json",
        report_name="hive_evolution_l1",
        ledger_detail=wave_detail,
    ),
    HiveEvolutionLevel(
        level=2,
        minimum_score=5100,
        seed_file="scored_seeds_m2.json",
        report_name="hive_evolution_l2",
        ledger_detail=wave_detail,
    ),
]

CASES = [(level, case) for level in LEVELS for case in level.cases()]
ROWS: list[dict[str, Any]] = []


def _case_id(value: Any) -> str:
    """Build readable pytest ids for both level and case parameters."""
    if isinstance(value, HiveEvolutionLevel):
        return f"l{value.level}"
    return str(value["label"])


class TestHiveEvolution:
    """Hive Evolution verifier tests across levels 1 and 2."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_report(self) -> None:
        """Print the score bars and the per-case score ledger."""
        bars = ", ".join(f"l{level.level}>={level.minimum_score}" for level in LEVELS)
        print(f"\nhive_evolution cases={len(CASES)} bars=({bars})")
        yield
        print("\nhive_evolution_ledger")
        print(ledger_text(ROWS))

    @pytest.mark.parametrize("level", LEVELS, ids=_case_id)
    def test_solver_bundle_present(self, level: HiveEvolutionLevel) -> None:
        """Verify the simulator, package manifest, and each level's solver entrypoint are present."""
        info = assert_solver_bundle(level.level)
        ROWS.append(result_row("bundle", f"l{level.level}", "ok", "-", "-", f"solver={info['solver']}"))

    def test_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("level,case", CASES, ids=_case_id)
    def test_campaign_score(self, level: HiveEvolutionLevel, case: dict[str, int | str]) -> None:
        """Verify each seeded campaign clears its level's score bar with status complete."""
        verify_hive_evolution_case(level, case, ROWS)
