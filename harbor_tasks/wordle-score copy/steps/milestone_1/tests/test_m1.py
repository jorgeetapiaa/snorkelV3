"""Milestone 1 verifier for Wordle Score."""

from __future__ import annotations

from typing import Any

import pytest

from common_wordle_score import (
    WordleScoreMilestone,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_wordle_score_case,
)


def short_word_detail(tournament: dict[str, Any]) -> str:
    """Summarize milestone 1 tournament outcome."""
    return f"failed={tournament.get('failed', 0)} avg_guesses={tournament.get('average_guesses', '-')}"


MILESTONE = WordleScoreMilestone(
    level=1,
    minimum_score=3500,
    seed_file="scored_seeds_m1.json",
    report_name="wordle_score_m1",
    ledger_detail=short_word_detail,
)
CASES = MILESTONE.cases()
ROWS: list[dict[str, Any]] = []


class TestMilestone1:
    """Milestone 1 verifier tests."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_short_word_report(self) -> None:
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
    def test_m1_short_word_score(self, case: dict[str, int | str]) -> None:
        """Verify the short-word tournament clears the milestone 1 score bar."""
        verify_wordle_score_case(MILESTONE, case, ROWS)
