"""Verifier for the Merchant Caravan grand-tour trade route."""

from __future__ import annotations

from typing import Any

import pytest

from common_merchant_caravan import (
    MerchantCaravanRoute,
    assert_frozen_hashes,
    assert_solver_bundle,
    ledger_text,
    result_row,
    verify_merchant_caravan_case,
)


def route_detail(state: dict[str, Any]) -> str:
    """Summarize one route's run outcome."""
    return f"end={state.get('end_reason', '-')} gold={state.get('gold', '-')}"


ROUTES = [
    MerchantCaravanRoute(
        level=3,
        minimum_score=7900,
        seed_file="scored_seeds_m3.json",
        report_name="merchant_caravan_l3",
        ledger_detail=route_detail,
    ),
]

CASES = [(route, case) for route in ROUTES for case in route.cases()]
ROWS: list[dict[str, Any]] = []


def _case_id(value: Any) -> str:
    """Build readable pytest ids for both route and case parameters."""
    if isinstance(value, MerchantCaravanRoute):
        return f"l{value.level}"
    return str(value["label"])


class TestMerchantCaravan:
    """Merchant Caravan verifier tests for the level 3 grand-tour route."""

    @pytest.fixture(scope="class", autouse=True)
    def publish_report(self) -> None:
        """Print the score bars and the per-case score ledger."""
        bars = ", ".join(f"l{route.level}>={route.minimum_score}" for route in ROUTES)
        print(f"\nmerchant_caravan cases={len(CASES)} bars=({bars})")
        yield
        print("\nmerchant_caravan_ledger")
        print(ledger_text(ROWS))

    @pytest.mark.parametrize("route", ROUTES, ids=_case_id)
    def test_solver_bundle_present(self, route: MerchantCaravanRoute) -> None:
        """Verify the simulator, package manifest, and each route's solver entrypoint are present."""
        info = assert_solver_bundle(route.level)
        ROWS.append(result_row("bundle", f"l{route.level}", "ok", "-", "-", f"solver={info['solver']}"))

    def test_source_hashes_intact(self) -> None:
        """Verify protected simulator files match the expected hash manifest."""
        info = assert_frozen_hashes()
        ROWS.append(result_row("hash", "-", "ok", "-", "-", f"files={info['file_count']}"))

    @pytest.mark.parametrize("route,case", CASES, ids=_case_id)
    def test_route_score(self, route: MerchantCaravanRoute, case: dict[str, int | str]) -> None:
        """Verify each seeded route clears its level's score bar with status complete."""
        verify_merchant_caravan_case(route, case, ROWS)
