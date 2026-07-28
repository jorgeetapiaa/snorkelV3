"""Independent verifier replay for the persistent caravan game journal."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
JOURNAL = APP_ROOT / "save" / "journal.jsonl"


def load_json(path: Path) -> dict[str, Any]:
    """Load one JSON object."""
    value = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(value, dict), f"{path} must contain an object"
    return value


MANIFEST = load_json(TEST_ROOT / "protected_assets.json")


def _manifest() -> dict[str, str]:
    value = MANIFEST.get("sha256")
    assert isinstance(value, dict) and value
    return dict(value)


PROTECTED = _manifest()
CAMPAIGN_FILES = MANIFEST.get("campaigns")
assert isinstance(CAMPAIGN_FILES, dict) and len(CAMPAIGN_FILES) >= 4


def assert_protected_game() -> None:
    """Verify game code, campaigns, and reference material are unchanged."""
    observed = {
        relative: hashlib.sha256((APP_ROOT / relative).read_bytes()).hexdigest()
        for relative in PROTECTED
    }
    assert observed == PROTECTED, "protected caravan game files were modified"
    roots = ["bin", "game", "campaigns", "field-guide"]
    inventory = {
        str(path.relative_to(APP_ROOT)): (
            "symlink" if path.is_symlink() else "directory" if path.is_dir() else "file"
        )
        for root in roots
        for path in (APP_ROOT / root).rglob("*")
    }
    expected = {path: "file" for path in set(PROTECTED) - {"package.json"}}
    assert inventory == expected, "protected caravan game inventory changed"


def load_campaigns() -> dict[str, dict[str, Any]]:
    """Load every fixed campaign from the game image."""
    campaigns: dict[str, dict[str, Any]] = {}
    for campaign_id, relative_path in sorted(CAMPAIGN_FILES.items()):
        path = APP_ROOT / relative_path
        campaign = load_json(path)
        assert campaign["scenario_id"] == campaign_id
        campaigns[campaign_id] = campaign
    return campaigns


def load_journal() -> list[dict[str, Any]]:
    """Load all nonblank move records from the persistent save journal."""
    assert JOURNAL.is_file(), "missing /app/save/journal.jsonl"
    moves = []
    for line_number, line in enumerate(JOURNAL.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            move = json.loads(line)
        except json.JSONDecodeError as error:
            raise AssertionError(f"journal line {line_number} is not JSON") from error
        assert isinstance(move, dict), f"journal line {line_number} must be an object"
        moves.append(move)
    return moves


def _integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _closed(value: object, keys: set[str], label: str) -> dict[str, Any]:
    assert isinstance(value, dict) and set(value) == keys, (
        f"{label} must contain exactly {sorted(keys)}"
    )
    return value


def replay_campaign(
    campaign: dict[str, Any],
    all_moves: list[dict[str, Any]],
) -> dict[str, Any]:
    """Replay one campaign from its journal records without importing game code."""
    goods = {good["id"]: good["weight"] for good in campaign["goods"]}
    markets = {town["id"]: town["market"] for town in campaign["towns"]}
    roads = {
        (road["from"], road["to"]): road["toll"]
        for road in campaign["roads"]
    }
    step = campaign.get("toll_weight_step", 0)
    assert _integer(step) and step >= 0, "toll_weight_step must be a non-negative integer"

    def fresh_desk() -> dict[str, dict[str, int]]:
        return {good_id: {"bought": 0, "sold": 0} for good_id in goods}

    state: dict[str, Any] = {
        "town": campaign["origin"],
        "coins": campaign["starting_coins"],
        "cargo": {good_id: 0 for good_id in goods},
        "visited": {campaign["origin"]},
        "legs": 0,
        "desk": fresh_desk(),
    }
    moves = [
        move for move in all_moves if move.get("campaign_id") == campaign["scenario_id"]
    ]
    for index, raw_move in enumerate(moves):
        action = raw_move.get("action")
        label = f"{campaign['scenario_id']} move {index}"
        if action in {"buy", "sell"}:
            move = _closed(
                raw_move,
                {"campaign_id", "action", "good", "quantity"},
                label,
            )
            good = move["good"]
            quantity = move["quantity"]
            assert good in goods and _integer(quantity) and quantity > 0, (
                f"{label} has an invalid good or quantity"
            )
            listing = markets[state["town"]].get(good, {})
            quote = listing.get("ask" if action == "buy" else "bid")
            assert _integer(quote), f"{label} uses an unavailable quote"
            impact = listing.get("impact", 0)
            assert _integer(impact) and impact >= 0, f"{label} has a bad impact value"
            desk = state["desk"][good]
            if action == "buy":
                prior = desk["bought"]
                cost = quote * quantity + impact * (
                    quantity * prior + quantity * (quantity - 1) // 2
                )
                used = sum(
                    state["cargo"][item] * weight for item, weight in goods.items()
                )
                assert used + goods[good] * quantity <= campaign["cargo_capacity"], (
                    f"{label} overfills the cargo hold"
                )
                assert cost <= state["coins"], f"{label} costs more coins than held"
                state["coins"] -= cost
                state["cargo"][good] += quantity
                desk["bought"] += quantity
            else:
                prior = desk["sold"]
                assert quantity <= state["cargo"][good], f"{label} sells cargo not held"
                assert quote - (prior + quantity - 1) * impact > 0, (
                    f"{label} sells past the market's paying limit"
                )
                revenue = quote * quantity - impact * (
                    quantity * prior + quantity * (quantity - 1) // 2
                )
                state["cargo"][good] -= quantity
                state["coins"] += revenue
                desk["sold"] += quantity
            continue
        if action == "travel":
            move = _closed(raw_move, {"campaign_id", "action", "to"}, label)
            edge = (state["town"], move["to"])
            assert edge in roads, f"{label} uses a missing road"
            assert move["to"] not in state["visited"], f"{label} revisits a town"
            assert state["legs"] < campaign["max_legs"], f"{label} exceeds max_legs"
            weight = sum(
                state["cargo"][item] * good_weight for item, good_weight in goods.items()
            )
            toll = roads[edge] + step * weight
            assert state["coins"] >= toll, f"{label} cannot pay its toll"
            state["coins"] -= toll
            state["town"] = move["to"]
            state["visited"].add(move["to"])
            state["legs"] += 1
            state["desk"] = fresh_desk()
            continue
        raise AssertionError(f"{label} has an unknown action")

    complete = (
        state["town"] == campaign["destination"]
        and all(quantity == 0 for quantity in state["cargo"].values())
        and state["coins"] >= campaign["minimum_final_coins"]
    )
    return {
        "campaign_id": campaign["scenario_id"],
        "complete": complete,
        "town": state["town"],
        "coins": state["coins"],
        "cargo": state["cargo"],
        "legs": state["legs"],
        "moves": len(moves),
    }
