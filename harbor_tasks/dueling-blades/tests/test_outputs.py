"""Verifier for the Dueling Blades fencing gauntlet."""

from __future__ import annotations

from typing import Any

import pytest

from common_dueling_blades import (
    DuelingBladesLevel,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_dueling_blades_case,
)


def gauntlet_detail(state: dict[str, Any]) -> str:
    """Summarize the run outcome."""
    return f"end={state.get('end_reason', '-')} defeated={state.get('opponents_defeated', '-')}"


LEVEL = DuelingBladesLevel(
    level=1,
    minimum_score=9750,
    seed_file="scored_seeds.json",
    report_name="dueling_blades",
    ledger_detail=gauntlet_detail,
)
CASES = LEVEL.cases()
ROWS: list[dict[str, Any]] = []


class TestDuelingBlades:
    """Dueling Blades verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_report(self) -> None:
        """Print level configuration and the score ledger."""
        print(f"\n{LEVEL.report_name} cases={len(CASES)} min_score={LEVEL.minimum_score}")
        yield
        print(f"\n{LEVEL.report_name}_ledger")
        print(ledger_text(ROWS))

    def test_solver_bundle_present(self) -> None:
        """Verify the simulator, package manifest, and solver entrypoint are present."""
        info = assert_solver_bundle()
        ROWS.append(result_row("bundle", "-", "ok", "-", "-", f"solver={info['solver']}"))

    def test_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
    def test_gauntlet_score(self, case: dict[str, int | str]) -> None:
        """Verify the gauntlet ends complete and clears the score bar for each seed."""
        verify_dueling_blades_case(LEVEL, case, ROWS)
