#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR/bin"

cat > "$APP_DIR/bin/caravan-plan" <<'PY'
#!/usr/bin/env python3
"""Compute a maximum-coin simple route by dynamic programming."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def feasible_holdings(weights: tuple[int, ...], capacity: int) -> list[tuple[int, ...]]:
    """Enumerate every integral cargo vector that fits the hold."""
    result: list[tuple[int, ...]] = []

    def extend(index: int, remaining: int, prefix: list[int]) -> None:
        if index == len(weights):
            result.append(tuple(prefix))
            return
        for quantity in range(remaining // weights[index] + 1):
            prefix.append(quantity)
            extend(index + 1, remaining - quantity * weights[index], prefix)
            prefix.pop()

    extend(0, capacity, [])
    return result


def simple_routes(
    origin: str,
    destination: str,
    max_legs: int,
    roads: dict[tuple[str, str], int],
) -> list[list[str]]:
    """Enumerate destination-reaching routes without repeated towns."""
    adjacency: dict[str, list[str]] = {}
    for source, target in roads:
        adjacency.setdefault(source, []).append(target)
    routes: list[list[str]] = []

    def visit(path: list[str]) -> None:
        current = path[-1]
        if current == destination:
            routes.append(path.copy())
            return
        if len(path) - 1 == max_legs:
            return
        for target in adjacency.get(current, []):
            if target not in path:
                path.append(target)
                visit(path)
                path.pop()

    visit([origin])
    return routes


def rebalance(
    town: str,
    goods: tuple[str, ...],
    market: dict[str, dict[str, int | None]],
    old: tuple[int, ...],
    new: tuple[int, ...],
    coins: int,
) -> tuple[int, list[dict[str, Any]]] | None:
    """Sell reductions first, then fund increases at the town's quotes."""
    balance = coins
    transactions: list[dict[str, Any]] = []
    for index, good_id in enumerate(goods):
        quantity = old[index] - new[index]
        if quantity <= 0:
            continue
        bid = market.get(good_id, {}).get("bid")
        if bid is None:
            return None
        balance += quantity * bid
        transactions.append(
            {"action": "sell", "town": town, "good": good_id, "quantity": quantity}
        )
    for index, good_id in enumerate(goods):
        quantity = new[index] - old[index]
        if quantity <= 0:
            continue
        ask = market.get(good_id, {}).get("ask")
        if ask is None or quantity * ask > balance:
            return None
        balance -= quantity * ask
        transactions.append(
            {"action": "buy", "town": town, "good": good_id, "quantity": quantity}
        )
    return balance, transactions


def plan_route(
    route: list[str],
    scenario: dict[str, Any],
    goods: tuple[str, ...],
    holdings: list[tuple[int, ...]],
    markets: dict[str, dict[str, dict[str, int | None]]],
    roads: dict[tuple[str, str], int],
) -> tuple[int, list[dict[str, Any]]] | None:
    """Optimize trades along one fixed route."""
    empty = tuple(0 for _ in goods)
    states: dict[tuple[int, ...], tuple[int, list[dict[str, Any]]]] = {
        empty: (scenario["starting_coins"], [])
    }
    for route_index, town in enumerate(route):
        at_destination = route_index == len(route) - 1
        candidates = [empty] if at_destination else holdings
        traded: dict[tuple[int, ...], tuple[int, list[dict[str, Any]]]] = {}
        for old, (coins, history) in states.items():
            for new in candidates:
                result = rebalance(town, goods, markets[town], old, new, coins)
                if result is None:
                    continue
                new_coins, transactions = result
                incumbent = traded.get(new)
                if incumbent is None or new_coins > incumbent[0]:
                    traded[new] = (new_coins, history + transactions)
        if not traded:
            return None
        if at_destination:
            return traded.get(empty)

        target = route[route_index + 1]
        toll = roads[(town, target)]
        states = {}
        travel = {"action": "travel", "from": town, "to": target, "toll_paid": toll}
        for cargo, (coins, history) in traded.items():
            if coins >= toll:
                states[cargo] = (coins - toll, history + [travel])
        if not states:
            return None
    return None


def solve(scenario: dict[str, Any]) -> dict[str, Any]:
    """Search all simple routes and return the richest legal itinerary."""
    goods = tuple(item["id"] for item in scenario["goods"])
    weights = tuple(item["weight"] for item in scenario["goods"])
    markets = {town["id"]: town["market"] for town in scenario["towns"]}
    roads = {(road["from"], road["to"]): road["toll"] for road in scenario["roads"]}
    routes = simple_routes(
        scenario["origin"],
        scenario["destination"],
        scenario["max_legs"],
        roads,
    )
    cargo_vectors = feasible_holdings(weights, scenario["cargo_capacity"])
    best: tuple[int, list[dict[str, Any]], list[str]] | None = None
    for route in routes:
        result = plan_route(route, scenario, goods, cargo_vectors, markets, roads)
        if result is None:
            continue
        coins, transactions = result
        if best is None or coins > best[0]:
            best = (coins, transactions, route)
    if best is None:
        raise ValueError("scenario has no affordable route to its destination")
    coins, transactions, route = best
    return {
        "schema_version": 1,
        "scenario_id": scenario["scenario_id"],
        "transactions": transactions,
        "summary": {
            "final_town": scenario["destination"],
            "legs_used": len(route) - 1,
            "final_coins": coins,
        },
    }


def main() -> int:
    """Read the scenario path and write the computed itinerary path."""
    if len(sys.argv) != 3:
        print("usage: caravan-plan SCENARIO_PATH ITINERARY_PATH", file=sys.stderr)
        return 2
    scenario = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    itinerary = solve(scenario)
    output_path = Path(sys.argv[2])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(itinerary, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
PY

chmod +x "$APP_DIR/bin/caravan-plan"
