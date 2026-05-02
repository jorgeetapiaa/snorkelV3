"""Single-stage verifier for candle-line."""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

from common_candle_line import (
    APP_DIR,
    EXPECTED_END_REASON,
    EXPECTED_STATUS,
    GAME_PATH,
    PACKAGE_PATH,
    SERVER_PATH,
    SOLVER_PATH,
    SRC_ROOT,
    assert_protected_hashes,
    load_scored_seeds,
    render_rows,
    run_seed,
    running_server,
)

MIN_SCORE = 52000
LEVEL = 1
CASES = load_scored_seeds()
ROWS: List[Dict[str, Any]] = []


def add_row(
    phase: str, case: str, result: str, score: Any, turn: Any, detail: str
) -> None:
    """Append one row to the verifier ledger."""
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
    """Print verifier configuration and the final row table."""
    print(f"\ncandle_line_config cases={CASES} min_score={MIN_SCORE}")
    yield
    print("\ncandle_line_ledger")
    print(render_rows(ROWS))


def test_runtime_bundle_present() -> None:
    """Verify the packaged JavaScript simulator files are present."""
    assert APP_DIR.exists(), "/app must exist"
    assert SRC_ROOT.exists(), "src must exist in /app"
    assert PACKAGE_PATH.exists(), "package.json must exist in /app"
    assert GAME_PATH.exists(), "game/index.mjs must exist in /app/src/game"
    assert SERVER_PATH.exists(), "server.mjs must exist in /app/src"
    assert SOLVER_PATH.exists(), "solver.mjs must exist in /app"
    add_row("bundle", "-", "ok", "-", "-", "js files and solver present")


def test_protected_hash_manifest() -> None:
    """Verify protected simulator files match the hash manifest."""
    info = assert_protected_hashes()
    add_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}")


@pytest.mark.parametrize("seed", CASES)
def test_scored_seed(seed: int) -> None:
    """Verify each scored seed completes above the score bar."""
    with running_server(level=LEVEL) as server:
        state = run_seed(server, seed)

    score = int(state.get("score", -(10**9)))
    turn = int(state.get("turn", -1))
    assert_protected_hashes()
    assert state.get("status") == EXPECTED_STATUS
    assert state.get("end_reason") == EXPECTED_END_REASON
    assert score >= MIN_SCORE, (
        f"score below threshold for seed {seed}: got {score}, need {MIN_SCORE}"
    )
    add_row(
        "case",
        str(seed),
        str(state.get("status")),
        score,
        turn,
        f"batches={state.get('ledger', {}).get('completed_batches')} stockouts={state.get('ledger', {}).get('stockouts')}",
    )
    print(f"candle_line seed {seed} passed score={score} turn={turn}")
