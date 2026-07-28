"""Verifier for the Trading Card Gauntlet."""

from __future__ import annotations

from typing import Any

import pytest

from common_trading_card import (
    TradingCardLevel,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_trading_card_case,
)

LEVEL = TradingCardLevel(level=1, minimum_score=650, seed_file="scored_seeds.json")

CASES = LEVEL.cases()
ROWS: list[dict[str, Any]] = []


def _case_id(case: dict[str, int | str]) -> str:
    """Build readable pytest ids for the case parameter."""
    return str(case["label"])


class TestTradingCard:
    """Trading Card Gauntlet verifier tests over the hidden seeds."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_report(self) -> None:
        """Print the score bar and the per-case score ledger."""
        print(f"\ntrading_card cases={len(CASES)} bar=>={LEVEL.minimum_score}")
        yield
        print("\ntrading_card_ledger")
        print(ledger_text(ROWS))

    def test_solver_bundle_present(self) -> None:
        """Verify the simulator, package manifest, and the solver entrypoint are present."""
        info = assert_solver_bundle(LEVEL.level)
        ROWS.append(result_row("bundle", "-", "ok", "-", "-", f"solver={info['solver']}"))

    def test_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("case", CASES, ids=_case_id)
    def test_gauntlet_score(self, case: dict[str, int | str]) -> None:
        """Verify each seeded gauntlet run clears the score bar with status complete."""
        verify_trading_card_case(LEVEL, case, ROWS)
