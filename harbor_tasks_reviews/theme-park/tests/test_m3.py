"""Milestone 3 verifier for Theme Park."""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

from common_theme_park import (
    EXPECTED_END_REASON,
    EXPECTED_STATUS,
    GAME_PATH,
    PACKAGE_PATH,
    SERVER_PATH,
    SRC_ROOT,
    assert_frozen_hashes,
    labeled_cases,
    load_seed_file,
    managed_server,
    run_case,
    solver_filename,
    solver_path,
    table,
)

LEVEL = 3
MIN_SCORE = 8050
CASES = labeled_cases(load_seed_file("scored_seeds_m3.json"))
ROWS: List[Dict[str, Any]] = []


def add_row(
    phase: str, case: str, result: str, score: Any, turn: Any, detail: str
) -> None:
    """Append one row to the milestone report."""
    ROWS.append(
        {
            "phase": phase,
            "case": case,
            "result": result,
            "score": score,
            "turn": turn,
            "detail": detail,
        }
    )


@pytest.fixture(scope="module", autouse=True)
def report() -> None:
    """Print the milestone 3 configuration and result ledger."""
    print(f"\ntheme_park_m3 cases={len(CASES)} min_score={MIN_SCORE}")
    yield
    print("\ntheme_park_m3_ledger")
    print(table(ROWS))


def test_m3_js_bundle_ready() -> None:
    """Verify the JavaScript simulator, package manifest, and solver entrypoint are present."""
    assert SRC_ROOT.exists(), "src must exist in /app"
    assert PACKAGE_PATH.exists(), "package.json must exist in /app"
    assert GAME_PATH.exists(), "game/index.mjs must exist in /app/src/game"
    assert SERVER_PATH.exists(), "server.mjs must exist in /app/src"
    assert solver_path(LEVEL).exists(), f"{solver_filename(LEVEL)} must exist in /app"
    add_row("bundle", "-", "ok", "-", "-", "js files and solver present")


def test_m3_static_hashes_match() -> None:
    """Verify protected simulator files match the expected hash manifest."""
    info = assert_frozen_hashes()
    add_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}")


@pytest.mark.parametrize("case", CASES, ids=lambda item: str(item["label"]))
def test_m3_case(case: Dict[str, int | str]) -> None:
    """Verify the three-day park scenario completes above the satisfaction bar."""
    label = str(case["label"])
    with managed_server(level=LEVEL) as server:
        state = run_case(server, case)

    score = int(state.get("score", -(10**9)))
    turn = int(state.get("turn", -1))
    assert_frozen_hashes()
    assert state.get("status") == EXPECTED_STATUS, (
        f"expected status {EXPECTED_STATUS!r} for {label}"
    )
    assert state.get("end_reason") == EXPECTED_END_REASON, (
        f"expected end_reason {EXPECTED_END_REASON!r} for {label}"
    )
    assert score >= MIN_SCORE, (
        f"score below milestone 3 bar for {label}: got {score}, need {MIN_SCORE}"
    )
    ledger = state.get("ledger", {})
    add_row(
        "case",
        label,
        str(state.get("status")),
        score,
        turn,
        f"moves={ledger.get('moves_accepted')} invalid={ledger.get('invalid_actions')}",
    )
    print(f"theme_park_m3 {label} passed score={score} turn={turn}")
