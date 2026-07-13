"""Independent verifier-side replay for caravan transaction itineraries."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
PLANNER = APP_ROOT / "bin" / "caravan-plan"
ASSET_MANIFEST = TEST_ROOT / "protected_assets.json"


class LedgerViolation(AssertionError):
    """Report an illegal transaction or mismatched itinerary summary."""


def load_json(path: Path) -> dict[str, Any]:
    """Read one JSON object from disk."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict), f"{path} must contain a JSON object"
    return payload


def _integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _closed_object(value: object, expected: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise LedgerViolation(f"{label} must be an object")
    if set(value) != expected:
        raise LedgerViolation(
            f"{label} has keys {sorted(value)}, expected exactly {sorted(expected)}"
        )
    return value


def assert_protected_assets() -> None:
    """Verify the published rules, sample data, and replay utility are unchanged."""
    manifest = load_json(ASSET_MANIFEST)
    expected = manifest.get("sha256")
    assert isinstance(expected, dict) and expected, "protected asset manifest is empty"
    observed: dict[str, str] = {}
    for relative_path in sorted(expected):
        path = APP_ROOT / relative_path
        assert path.is_file(), f"protected asset is missing: {relative_path}"
        observed[relative_path] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert observed == expected, "published caravan assets were modified"


def invoke_planner(scenario_path: Path, output_path: Path) -> dict[str, Any]:
    """Run the submitted CLI with the documented two-path interface."""
    assert PLANNER.is_file(), "missing /app/bin/caravan-plan"
    assert os.access(PLANNER, os.X_OK), "/app/bin/caravan-plan is not executable"
    completed = subprocess.run(
        [str(PLANNER), str(scenario_path), str(output_path)],
        cwd=APP_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, (
        f"planner exited {completed.returncode}\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )
    assert output_path.is_file(), "planner did not create the requested itinerary path"
    try:
        itinerary = load_json(output_path)
    except (OSError, json.JSONDecodeError) as error:
        raise AssertionError(f"planner output is not valid JSON: {error}") from error
    assert_protected_assets()
    return itinerary


def replay_plan(scenario: dict[str, Any], itinerary: dict[str, Any]) -> dict[str, int | str]:
    """Replay a submitted itinerary without importing the public engine."""
    scenario = _closed_object(
        scenario,
        {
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
        },
        "scenario",
    )
    itinerary = _closed_object(
        itinerary,
        {"schema_version", "scenario_id", "transactions", "summary"},
        "itinerary",
    )
    if itinerary["schema_version"] != 1:
        raise LedgerViolation("schema_version must equal 1")
    if itinerary["scenario_id"] != scenario["scenario_id"]:
        raise LedgerViolation("itinerary scenario_id does not match its input")
    if not isinstance(itinerary["transactions"], list):
        raise LedgerViolation("transactions must be an array")

    weights: dict[str, int] = {}
    for index, raw_good in enumerate(scenario["goods"]):
        good = _closed_object(raw_good, {"id", "weight"}, f"goods[{index}]")
        if (
            not isinstance(good["id"], str)
            or good["id"] in weights
            or not _integer(good["weight"])
            or good["weight"] <= 0
        ):
            raise LedgerViolation(f"goods[{index}] is invalid")
        weights[good["id"]] = good["weight"]

    markets: dict[str, dict[str, dict[str, int | None]]] = {}
    for index, raw_town in enumerate(scenario["towns"]):
        town = _closed_object(raw_town, {"id", "market"}, f"towns[{index}]")
        if not isinstance(town["id"], str) or town["id"] in markets:
            raise LedgerViolation(f"towns[{index}] has an invalid or duplicate id")
        if not isinstance(town["market"], dict):
            raise LedgerViolation(f"towns[{index}].market must be an object")
        quotes: dict[str, dict[str, int | None]] = {}
        for good_id, raw_quote in town["market"].items():
            if good_id not in weights:
                raise LedgerViolation(f"town {town['id']!r} quotes unknown good {good_id!r}")
            quote = _closed_object(raw_quote, {"ask", "bid"}, f"{town['id']}.{good_id}")
            for side in ("ask", "bid"):
                price = quote[side]
                if price is not None and (not _integer(price) or price <= 0):
                    raise LedgerViolation(f"{town['id']}.{good_id}.{side} is invalid")
            quotes[good_id] = {"ask": quote["ask"], "bid": quote["bid"]}
        markets[town["id"]] = quotes

    roads: dict[tuple[str, str], int] = {}
    for index, raw_road in enumerate(scenario["roads"]):
        road = _closed_object(raw_road, {"from", "to", "toll"}, f"roads[{index}]")
        edge = (road["from"], road["to"])
        if (
            edge[0] not in markets
            or edge[1] not in markets
            or edge in roads
            or not _integer(road["toll"])
            or road["toll"] < 0
        ):
            raise LedgerViolation(f"roads[{index}] is invalid")
        roads[edge] = road["toll"]

    current = scenario["origin"]
    if current not in markets or scenario["destination"] not in markets:
        raise LedgerViolation("origin or destination is not a known town")
    coins = scenario["starting_coins"]
    capacity = scenario["cargo_capacity"]
    inventory = {good_id: 0 for good_id in weights}
    visited = {current}
    legs = 0

    for index, raw_transaction in enumerate(itinerary["transactions"]):
        if not isinstance(raw_transaction, dict):
            raise LedgerViolation(f"transactions[{index}] must be an object")
        action = raw_transaction.get("action")
        label = f"transactions[{index}]"
        if action in {"buy", "sell"}:
            transaction = _closed_object(
                raw_transaction,
                {"action", "town", "good", "quantity"},
                label,
            )
            good_id = transaction["good"]
            quantity = transaction["quantity"]
            if transaction["town"] != current:
                raise LedgerViolation(f"{label} names a town other than the current town")
            if good_id not in weights or not _integer(quantity) or quantity <= 0:
                raise LedgerViolation(f"{label} has an invalid good or quantity")
            quote = markets[current].get(good_id)
            if quote is None:
                raise LedgerViolation(f"{label} uses an unquoted good")
            if action == "buy":
                price = quote["ask"]
                if price is None:
                    raise LedgerViolation(f"{label} buys where no ask exists")
                used_weight = sum(inventory[item] * weight for item, weight in weights.items())
                if used_weight + quantity * weights[good_id] > capacity:
                    raise LedgerViolation(f"{label} exceeds cargo_capacity")
                if quantity * price > coins:
                    raise LedgerViolation(f"{label} spends more coins than available")
                inventory[good_id] += quantity
                coins -= quantity * price
            else:
                price = quote["bid"]
                if price is None:
                    raise LedgerViolation(f"{label} sells where no bid exists")
                if quantity > inventory[good_id]:
                    raise LedgerViolation(f"{label} sells more units than held")
                inventory[good_id] -= quantity
                coins += quantity * price
            continue

        if action == "travel":
            transaction = _closed_object(
                raw_transaction,
                {"action", "from", "to", "toll_paid"},
                label,
            )
            edge = (transaction["from"], transaction["to"])
            if edge[0] != current or edge not in roads:
                raise LedgerViolation(f"{label} is not a listed outgoing road")
            if edge[1] in visited:
                raise LedgerViolation(f"{label} revisits {edge[1]!r}")
            toll = roads[edge]
            if transaction["toll_paid"] != toll or toll > coins:
                raise LedgerViolation(f"{label} has an incorrect or unaffordable toll")
            legs += 1
            if legs > scenario["max_legs"]:
                raise LedgerViolation(f"{label} exceeds max_legs")
            coins -= toll
            current = edge[1]
            visited.add(current)
            continue

        raise LedgerViolation(f"{label} has an unknown action")

    if current != scenario["destination"]:
        raise LedgerViolation("route does not end at destination")
    if any(inventory.values()):
        raise LedgerViolation("route ends with cargo aboard")
    computed = {"final_town": current, "legs_used": legs, "final_coins": coins}
    summary = _closed_object(
        itinerary["summary"],
        {"final_town", "legs_used", "final_coins"},
        "summary",
    )
    if summary != computed:
        raise LedgerViolation(f"declared summary differs from computed summary {computed}")
    return computed
