"""Independent journal replay and protected-asset checks for the siege game."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

APP_ROOT = Path("/app")
TEST_ROOT = Path("/tests")
JOURNAL = APP_ROOT / "save" / "journal.jsonl"

EMPLACEMENTS: dict[str, dict[str, Any]] = {
    "archer": {
        "cost": 45,
        "damage": 10,
        "range": 10,
        "cooldown": 2,
        "multipliers": {"infantry": 1.5, "cavalry": 0.8, "siege": 0.5},
    },
    "oil": {
        "cost": 65,
        "damage": 35,
        "range": 3,
        "cooldown": 6,
        "multipliers": {"infantry": 1.4, "cavalry": 1.25, "siege": 0.6},
    },
    "ballista": {
        "cost": 80,
        "damage": 32,
        "range": 16,
        "cooldown": 4,
        "multipliers": {"infantry": 0.7, "cavalry": 1.25, "siege": 1.8},
    },
}

ATTACKERS: dict[str, dict[str, Any]] = {
    "infantry": {
        "hp": 42,
        "speed": 0.8,
        "wall_damage": 8,
        "attack_interval": 3,
        "bounty": 7,
    },
    "cavalry": {
        "hp": 68,
        "speed": 1.3,
        "wall_damage": 13,
        "attack_interval": 3,
        "bounty": 11,
    },
    "siege": {
        "hp": 145,
        "speed": 0.35,
        "wall_damage": 22,
        "attack_interval": 6,
        "bounty": 24,
        "stand_off": 5,
    },
}

MAX_LEVEL = 3
REPAIR_COST = 2
SELL_FACTOR = 0.65
TICK_CAP = 1200


def load_json(path: Path) -> Any:
    """Load one JSON document from disk."""
    return json.loads(path.read_text(encoding="utf-8"))


MANIFEST = load_json(TEST_ROOT / "protected_assets.json")
CAMPAIGN_FILES: dict[str, str] = MANIFEST["campaigns"]
PROTECTED: dict[str, str] = MANIFEST["sha256"]
CAMPAIGN_IDS = sorted(CAMPAIGN_FILES)


def assert_protected_assets() -> None:
    """Verify protected files and directory inventories have not changed."""
    observed = {
        relative: hashlib.sha256((APP_ROOT / relative).read_bytes()).hexdigest()
        for relative in PROTECTED
    }
    assert observed == PROTECTED, "protected castle defense assets were modified"

    roots = ("bin", "game", "campaigns", "field-guide")
    inventory = {
        str(path.relative_to(APP_ROOT)): (
            "symlink" if path.is_symlink() else "directory" if path.is_dir() else "file"
        )
        for root in roots
        for path in (APP_ROOT / root).rglob("*")
    }
    expected_files = {path for path in PROTECTED if path != "package.json"}
    expected: dict[str, str] = {path: "file" for path in expected_files}
    for filename in expected_files:
        parent = Path(filename).parent
        while "/" in str(parent):
            expected.setdefault(str(parent), "directory")
            parent = parent.parent
    assert inventory == expected, "protected castle defense inventory changed"


def load_journal() -> list[dict[str, Any]]:
    """Read and validate the persistent JSONL move journal."""
    assert JOURNAL.is_file(), "missing /app/save/journal.jsonl"
    moves: list[dict[str, Any]] = []
    for number, line in enumerate(JOURNAL.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as error:
            raise AssertionError(f"journal line {number} is not valid JSON") from error
        assert isinstance(value, dict), f"journal line {number} must be an object"
        assert value.get("campaign_id") in CAMPAIGN_IDS, (
            f"journal line {number} names an unknown campaign"
        )
        moves.append(value)
    return moves


def initial_state(campaign: dict[str, Any]) -> dict[str, Any]:
    """Create the initial verifier state for one campaign."""
    return {
        "status": "active",
        "end_reason": None,
        "supply": campaign["start_supply"],
        "wave": 0,
        "walls": [
            {
                "segment": segment,
                "integrity": campaign["wall_integrity"],
                "max_integrity": campaign["wall_integrity"],
            }
            for segment in range(campaign["wall_segments"])
        ],
        "slots": [
            {"slot": slot, "position": position, "emplacement": None}
            for slot, position in enumerate(campaign["slot_positions"])
        ],
        "score": 0,
        "kills": 0,
    }


def require_integer(value: Any, name: str) -> int:
    """Require a JSON integer while rejecting booleans."""
    assert isinstance(value, int) and not isinstance(value, bool), f"{name} must be an integer"
    return value


def js_round(value: float) -> int:
    """Match JavaScript Math.round for the positive values used by the game."""
    return math.floor(value + 0.5)


def emplacement_stats(emplacement: dict[str, Any]) -> dict[str, Any]:
    """Return level-scaled combat statistics."""
    base = EMPLACEMENTS[emplacement["type"]]
    scale = 1 + (emplacement["level"] - 1) * 0.45
    return {
        "damage": js_round(base["damage"] * scale),
        "range": base["range"] + emplacement["level"] - 1,
        "cooldown": base["cooldown"],
        "multipliers": base["multipliers"],
    }


def upgrade_cost(emplacement: dict[str, Any]) -> int:
    """Return the supply cost of the next emplacement level."""
    base = EMPLACEMENTS[emplacement["type"]]
    return js_round(base["cost"] * (0.7 + 0.25 * emplacement["level"]))


def apply_build(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal build move."""
    slot_index = require_integer(move.get("slot"), "slot")
    assert 0 <= slot_index < len(state["slots"]), "slot index out of range"
    slot = state["slots"][slot_index]
    assert slot["emplacement"] is None, "slot is occupied"
    kind = move.get("emplacement")
    assert kind in EMPLACEMENTS, "unknown emplacement"
    cost = EMPLACEMENTS[kind]["cost"]
    assert state["supply"] >= cost, "not enough supply"
    state["supply"] -= cost
    slot["emplacement"] = {"type": kind, "level": 1, "invested": cost}


def apply_upgrade(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal upgrade move."""
    slot_index = require_integer(move.get("slot"), "slot")
    assert 0 <= slot_index < len(state["slots"]), "slot index out of range"
    emplacement = state["slots"][slot_index]["emplacement"]
    assert emplacement is not None, "slot is empty"
    assert emplacement["level"] < MAX_LEVEL, "emplacement is at maximum level"
    cost = upgrade_cost(emplacement)
    assert state["supply"] >= cost, "not enough supply"
    state["supply"] -= cost
    emplacement["level"] += 1
    emplacement["invested"] += cost


def apply_sell(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal sell move."""
    slot_index = require_integer(move.get("slot"), "slot")
    assert 0 <= slot_index < len(state["slots"]), "slot index out of range"
    slot = state["slots"][slot_index]
    assert slot["emplacement"] is not None, "slot is empty"
    state["supply"] += math.floor(slot["emplacement"]["invested"] * SELL_FACTOR)
    slot["emplacement"] = None


def apply_repair(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal wall repair."""
    segment = require_integer(move.get("segment"), "segment")
    assert 0 <= segment < len(state["walls"]), "wall segment out of range"
    requested = require_integer(move.get("amount"), "amount")
    assert requested > 0, "repair amount must be positive"
    wall = state["walls"][segment]
    amount = min(requested, wall["max_integrity"] - wall["integrity"])
    assert amount > 0, "wall segment is already at full integrity"
    cost = amount * REPAIR_COST
    assert state["supply"] >= cost, "not enough supply"
    state["supply"] -= cost
    wall["integrity"] += amount


def spawn_wave(campaign: dict[str, Any], wave_index: int) -> list[dict[str, Any]]:
    """Expand campaign wave groups into deterministic attacker instances."""
    wave = campaign["waves"][wave_index]
    units: list[dict[str, Any]] = []
    unit_id = 0
    for group in wave["groups"]:
        for count in range(group["count"]):
            base = ATTACKERS[group["type"]]
            units.append(
                {
                    "id": unit_id,
                    "type": group["type"],
                    "segment": group["segment"],
                    "spawn_tick": count * group["interval"],
                    "hp": js_round(base["hp"] * wave.get("hp_scale", 1)),
                    "distance": float(campaign["approach_distance"]),
                    "attack_clock": 0,
                    "spawned": False,
                    "alive": True,
                }
            )
            unit_id += 1
    return units


def target_distance(slot: dict[str, Any], unit: dict[str, Any]) -> float:
    """Compute range usage from a slot to an attacker."""
    return unit["distance"] + abs(slot["position"] - unit["segment"]) * 2


def choose_target(
    slot: dict[str, Any],
    stats: dict[str, Any],
    units: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Choose the closest covered target with deterministic tie breaking."""
    candidates = [
        unit
        for unit in units
        if unit["spawned"]
        and unit["alive"]
        and target_distance(slot, unit) <= stats["range"]
    ]
    candidates.sort(
        key=lambda unit: (
            unit["distance"],
            0 if unit["type"] == "siege" else 1,
            unit["id"],
        )
    )
    return candidates[0] if candidates else None


def damage_unit(unit: dict[str, Any], damage: int, report: dict[str, int]) -> None:
    """Damage one attacker and account for a kill."""
    if not unit["alive"]:
        return
    unit["hp"] -= damage
    if unit["hp"] <= 0:
        unit["alive"] = False
        report["kills"] += 1
        report["bounty"] += ATTACKERS[unit["type"]]["bounty"]


def fire_emplacement(
    slot: dict[str, Any],
    gun: dict[str, Any],
    target: dict[str, Any],
    units: list[dict[str, Any]],
    report: dict[str, int],
) -> None:
    """Resolve one emplacement shot, including boiling-oil splash."""
    stats = gun["stats"]
    if slot["emplacement"]["type"] == "oil":
        for unit in units:
            if not unit["spawned"] or not unit["alive"]:
                continue
            if abs(unit["segment"] - target["segment"]) > 1:
                continue
            if abs(unit["distance"] - target["distance"]) > 1.5:
                continue
            damage = max(
                1,
                js_round(stats["damage"] * stats["multipliers"][unit["type"]]),
            )
            damage_unit(unit, damage, report)
    else:
        damage = max(
            1,
            js_round(stats["damage"] * stats["multipliers"][target["type"]]),
        )
        damage_unit(target, damage, report)


def attack_walls(
    state: dict[str, Any],
    units: list[dict[str, Any]],
    report: dict[str, int],
) -> None:
    """Advance living attackers and resolve wall strikes."""
    for unit in units:
        if not unit["spawned"] or not unit["alive"]:
            continue
        base = ATTACKERS[unit["type"]]
        stop = base.get("stand_off", 0)
        if unit["distance"] > stop:
            unit["distance"] = max(stop, unit["distance"] - base["speed"])
            continue
        if unit["attack_clock"] > 0:
            unit["attack_clock"] -= 1
            continue
        unit["attack_clock"] = base["attack_interval"]
        wall = state["walls"][unit["segment"]]
        wall["integrity"] = max(0, wall["integrity"] - base["wall_damage"])
        report["wall_damage"] += base["wall_damage"]
        if wall["integrity"] <= 0:
            state["status"] = "complete"
            state["end_reason"] = "wall_breached"
            return


def resolve_wave(campaign: dict[str, Any], state: dict[str, Any]) -> None:
    """Replay one complete deterministic assault wave."""
    units = spawn_wave(campaign, state["wave"])
    guns = [
        {"stats": emplacement_stats(slot["emplacement"]), "cooldown": 0}
        if slot["emplacement"]
        else None
        for slot in state["slots"]
    ]
    report = {"kills": 0, "bounty": 0, "wall_damage": 0}

    for tick in range(TICK_CAP):
        if not any(not unit["spawned"] or unit["alive"] for unit in units):
            break
        if state["status"] != "active":
            break
        for unit in units:
            if not unit["spawned"] and unit["spawn_tick"] <= tick:
                unit["spawned"] = True
        for index, gun in enumerate(guns):
            if gun is None:
                continue
            if gun["cooldown"] > 0:
                gun["cooldown"] -= 1
                continue
            target = choose_target(state["slots"][index], gun["stats"], units)
            if target is None:
                continue
            fire_emplacement(state["slots"][index], gun, target, units, report)
            gun["cooldown"] = gun["stats"]["cooldown"]
        attack_walls(state, units, report)

    state["kills"] += report["kills"]
    state["supply"] += report["bounty"]
    state["score"] += 100 + report["kills"] * 4
    state["wave"] += 1
    if state["status"] == "active" and state["wave"] >= len(campaign["waves"]):
        state["status"] = "complete"
        state["end_reason"] = "siege_lifted"
        state["score"] += (
            sum(wall["integrity"] for wall in state["walls"]) * 2
            + state["supply"]
        )
    elif state["status"] == "active":
        state["supply"] += campaign["between_wave_supply"]


def apply_move(
    campaign: dict[str, Any],
    state: dict[str, Any],
    move: dict[str, Any],
) -> None:
    """Apply one journal move with the independent verifier rules."""
    assert state["status"] == "active", "move follows completed campaign"
    action = move.get("action")
    if action == "build":
        apply_build(state, move)
    elif action == "upgrade":
        apply_upgrade(state, move)
    elif action == "sell":
        apply_sell(state, move)
    elif action == "repair":
        apply_repair(state, move)
    elif action == "start":
        resolve_wave(campaign, state)
    else:
        raise AssertionError("unknown journal action")


def replay_campaign(
    campaign: dict[str, Any],
    moves: list[dict[str, Any]],
) -> dict[str, Any]:
    """Replay the selected campaign's legal journal moves."""
    state = initial_state(campaign)
    for move in moves:
        if move["campaign_id"] == campaign["campaign_id"]:
            apply_move(campaign, state, move)
    return state
