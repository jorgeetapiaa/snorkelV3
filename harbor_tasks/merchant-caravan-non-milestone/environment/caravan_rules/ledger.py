"""Deterministic ledger replay for file-based caravan plans."""

from __future__ import annotations

from typing import Any


class ReplayError(ValueError):
    """Raised when a scenario or itinerary violates the caravan contract."""


def _is_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_keys(value: object, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ReplayError(f"{label} must be an object")
    if set(value) != keys:
        raise ReplayError(f"{label} keys must be {sorted(keys)}")
    return value


def _scenario_tables(
    scenario: dict[str, Any],
) -> tuple[dict[str, int], dict[str, dict[str, dict[str, int | None]]], dict[tuple[str, str], int]]:
    goods: dict[str, int] = {}
    for index, item in enumerate(scenario.get("goods", [])):
        row = _require_keys(item, {"id", "weight"}, f"goods[{index}]")
        good_id = row["id"]
        weight = row["weight"]
        if not isinstance(good_id, str) or not good_id or not _is_integer(weight) or weight <= 0:
            raise ReplayError(f"goods[{index}] has an invalid id or weight")
        if good_id in goods:
            raise ReplayError(f"duplicate good {good_id!r}")
        goods[good_id] = weight

    towns: dict[str, dict[str, dict[str, int | None]]] = {}
    for index, item in enumerate(scenario.get("towns", [])):
        row = _require_keys(item, {"id", "market"}, f"towns[{index}]")
        town_id = row["id"]
        market = row["market"]
        if not isinstance(town_id, str) or not town_id or not isinstance(market, dict):
            raise ReplayError(f"towns[{index}] has an invalid id or market")
        if town_id in towns:
            raise ReplayError(f"duplicate town {town_id!r}")
        quotes: dict[str, dict[str, int | None]] = {}
        for good_id, raw_quote in market.items():
            if good_id not in goods:
                raise ReplayError(f"town {town_id!r} quotes unknown good {good_id!r}")
            quote = _require_keys(raw_quote, {"ask", "bid"}, f"{town_id}.{good_id}")
            for field in ("ask", "bid"):
                price = quote[field]
                if price is not None and (not _is_integer(price) or price <= 0):
                    raise ReplayError(f"{town_id}.{good_id}.{field} must be null or a positive integer")
            quotes[good_id] = {"ask": quote["ask"], "bid": quote["bid"]}
        towns[town_id] = quotes

    roads: dict[tuple[str, str], int] = {}
    for index, item in enumerate(scenario.get("roads", [])):
        row = _require_keys(item, {"from", "to", "toll"}, f"roads[{index}]")
        edge = (row["from"], row["to"])
        toll = row["toll"]
        if edge[0] not in towns or edge[1] not in towns or edge[0] == edge[1]:
            raise ReplayError(f"roads[{index}] has an invalid endpoint")
        if not _is_integer(toll) or toll < 0:
            raise ReplayError(f"roads[{index}].toll must be a nonnegative integer")
        if edge in roads:
            raise ReplayError(f"duplicate road {edge!r}")
        roads[edge] = toll

    if not goods or not towns or not roads:
        raise ReplayError("scenario must contain goods, towns, and roads")
    return goods, towns, roads


def replay_itinerary(scenario: dict[str, Any], itinerary: dict[str, Any]) -> dict[str, int | str]:
    """Replay an itinerary and return its computed terminal summary."""
    scenario_keys = {
        "scenario_id",
        "origin",
        "destination",
        "starting_coins",
        "cargo_capacity",
        "max_legs",
        "minimum_final_coins",
        "goods",
        "towns",
        "roads",
    }
    scenario = _require_keys(scenario, scenario_keys, "scenario")
    goods, towns, roads = _scenario_tables(scenario)

    if scenario["origin"] not in towns or scenario["destination"] not in towns:
        raise ReplayError("origin and destination must name scenario towns")
    for field in ("starting_coins", "cargo_capacity", "max_legs", "minimum_final_coins"):
        value = scenario[field]
        if not _is_integer(value) or value < 0:
            raise ReplayError(f"scenario.{field} must be a nonnegative integer")

    itinerary = _require_keys(
        itinerary,
        {"schema_version", "scenario_id", "transactions", "summary"},
        "itinerary",
    )
    if itinerary["schema_version"] != 1:
        raise ReplayError("schema_version must be 1")
    if itinerary["scenario_id"] != scenario["scenario_id"]:
        raise ReplayError("scenario_id does not match")
    if not isinstance(itinerary["transactions"], list):
        raise ReplayError("transactions must be an array")

    current = scenario["origin"]
    coins = scenario["starting_coins"]
    capacity = scenario["cargo_capacity"]
    inventory = {good_id: 0 for good_id in goods}
    visited = {current}
    legs = 0

    for index, raw_transaction in enumerate(itinerary["transactions"]):
        if not isinstance(raw_transaction, dict):
            raise ReplayError(f"transactions[{index}] must be an object")
        action = raw_transaction.get("action")
        label = f"transactions[{index}]"

        if action in {"buy", "sell"}:
            transaction = _require_keys(
                raw_transaction,
                {"action", "town", "good", "quantity"},
                label,
            )
            town = transaction["town"]
            good_id = transaction["good"]
            quantity = transaction["quantity"]
            if town != current:
                raise ReplayError(f"{label} occurs in {town!r}, but caravan is in {current!r}")
            if good_id not in goods or not _is_integer(quantity) or quantity <= 0:
                raise ReplayError(f"{label} has an invalid good or quantity")
            quote = towns[current].get(good_id)
            if quote is None:
                raise ReplayError(f"{current!r} has no market for {good_id!r}")

            if action == "buy":
                ask = quote["ask"]
                if ask is None:
                    raise ReplayError(f"{current!r} does not sell {good_id!r}")
                cargo_weight = sum(inventory[item] * weight for item, weight in goods.items())
                if cargo_weight + quantity * goods[good_id] > capacity:
                    raise ReplayError(f"{label} exceeds cargo capacity")
                cost = quantity * ask
                if cost > coins:
                    raise ReplayError(f"{label} exceeds available coins")
                coins -= cost
                inventory[good_id] += quantity
            else:
                bid = quote["bid"]
                if bid is None:
                    raise ReplayError(f"{current!r} does not buy {good_id!r}")
                if quantity > inventory[good_id]:
                    raise ReplayError(f"{label} sells more than the caravan holds")
                inventory[good_id] -= quantity
                coins += quantity * bid
            continue

        if action == "travel":
            transaction = _require_keys(
                raw_transaction,
                {"action", "from", "to", "toll_paid"},
                label,
            )
            edge = (transaction["from"], transaction["to"])
            if edge[0] != current or edge not in roads:
                raise ReplayError(f"{label} does not use an outgoing road from {current!r}")
            if edge[1] in visited:
                raise ReplayError(f"{label} revisits town {edge[1]!r}")
            toll = roads[edge]
            if transaction["toll_paid"] != toll:
                raise ReplayError(f"{label}.toll_paid does not match the road toll")
            if toll > coins:
                raise ReplayError(f"{label} cannot pay its toll")
            legs += 1
            if legs > scenario["max_legs"]:
                raise ReplayError(f"{label} exceeds max_legs")
            coins -= toll
            current = edge[1]
            visited.add(current)
            continue

        raise ReplayError(f"{label}.action must be buy, sell, or travel")

    if current != scenario["destination"]:
        raise ReplayError("itinerary does not finish at the destination")
    if any(inventory.values()):
        raise ReplayError("itinerary finishes with cargo still aboard")

    computed = {"final_town": current, "legs_used": legs, "final_coins": coins}
    summary = _require_keys(
        itinerary["summary"],
        {"final_town", "legs_used", "final_coins"},
        "summary",
    )
    if summary != computed:
        raise ReplayError(f"summary does not match replay result {computed}")
    return computed
