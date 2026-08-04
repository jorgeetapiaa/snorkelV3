"""Independent journal replay and protected-asset checks for the immune game."""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any

APP_ROOT = Path(os.environ.get("VESSEL_APP_ROOT", "/app"))
TEST_ROOT = Path(os.environ.get("VESSEL_TEST_ROOT", "/tests"))
JOURNAL = APP_ROOT / "save" / "journal.jsonl"

CELL_TYPES: dict[str, dict[str, Any]] = {
    "antibody": {
        "cost": 40,
        "damage": 8,
        "range": 4,
        "cooldown": 2,
        "inflammation": 0,
        "multipliers": {"bacteria": 1.7, "virus": 1.0, "parasite": 0.5},
    },
    "phagocyte": {
        "cost": 55,
        "damage": 20,
        "range": 2,
        "cooldown": 4,
        "inflammation": 0,
        "multipliers": {"bacteria": 1.0, "virus": 0.5, "parasite": 1.7},
    },
    "cytotoxic": {
        "cost": 70,
        "damage": 16,
        "range": 3,
        "cooldown": 3,
        "inflammation": 1,
        "multipliers": {"bacteria": 0.5, "virus": 1.7, "parasite": 1.0},
    },
}

PATHOGENS: dict[str, dict[str, Any]] = {
    "bacteria": {"hp": 28, "speed": 0.5, "organ_damage": 8, "bounty": 5, "split_interval": 9},
    "virus": {"hp": 40, "speed": 0.6, "organ_damage": 10, "bounty": 8, "disable": 5},
    "parasite": {"hp": 65, "speed": 0.4, "organ_damage": 12, "bounty": 12, "drain": 1},
}

MAX_LEVEL = 3
SOOTHE_COST = 3
RECALL_FACTOR = 0.65
TICK_CAP = 1500
MAX_POPULATION = 80
INFLAMMATION_TOLERANCE = 12
MEMORY_CAP = 5
MEMORY_STEP = 0.08
PARASITE_EVASION = 0.5


def load_json(path: Path) -> Any:
    """Load one JSON document from disk."""
    return json.loads(path.read_text(encoding="utf-8"))


MANIFEST = load_json(TEST_ROOT / "protected_assets.json")
SCENARIO_FILES: dict[str, str] = MANIFEST["scenarios"]
PROTECTED: dict[str, str] = MANIFEST["sha256"]
SCENARIO_IDS = sorted(SCENARIO_FILES)


def assert_protected_assets() -> None:
    """Verify protected files and directory inventories have not changed."""
    observed = {
        relative: hashlib.sha256((APP_ROOT / relative).read_bytes()).hexdigest()
        for relative in PROTECTED
    }
    assert observed == PROTECTED, "protected immune defense assets were modified"

    roots = ("bin", "sim", "scenarios", "field-guide")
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
    assert inventory == expected, "protected immune defense inventory changed"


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
        assert value.get("scenario_id") in SCENARIO_IDS, (
            f"journal line {number} names an unknown scenario"
        )
        moves.append(value)
    return moves


def initial_state(scenario: dict[str, Any]) -> dict[str, Any]:
    """Create the initial verifier state for one scenario."""
    return {
        "status": "active",
        "end_reason": None,
        "budget": scenario["start_budget"],
        "wave": 0,
        "vessel_length": scenario["vessel_length"],
        "organ": {
            "integrity": scenario["organ_integrity"],
            "max_integrity": scenario["organ_integrity"],
        },
        "inflammation": [0 for _ in range(scenario["vessel_length"])],
        "memory": {"antibody": 0, "phagocyte": 0, "cytotoxic": 0},
        "slots": [
            {"slot": slot, "position": position, "cell": None}
            for slot, position in enumerate(scenario["slot_positions"])
        ],
        "score": 0,
        "cleared": 0,
        "leaks": 0,
    }


def require_integer(value: Any, name: str) -> int:
    """Require a JSON integer while rejecting booleans."""
    assert isinstance(value, int) and not isinstance(value, bool), f"{name} must be an integer"
    return value


def js_round(value: float) -> int:
    """Match JavaScript Math.round for the positive values used by the game."""
    return math.floor(value + 0.5)


def counters(cell_type: str, pathogen_type: str) -> bool:
    """Return whether a cell type is strong against a pathogen type."""
    return CELL_TYPES[cell_type]["multipliers"][pathogen_type] >= 1.5


def cell_stats(cell: dict[str, Any]) -> dict[str, Any]:
    """Return level-scaled combat statistics."""
    base = CELL_TYPES[cell["type"]]
    scale = 1 + (cell["level"] - 1) * 0.45
    return {
        "damage": js_round(base["damage"] * scale),
        "range": base["range"] + cell["level"] - 1,
        "cooldown": base["cooldown"],
        "inflammation": base["inflammation"],
        "multipliers": base["multipliers"],
    }


def reinforce_cost(cell: dict[str, Any]) -> int:
    """Return the budget cost of the next cell level."""
    base = CELL_TYPES[cell["type"]]
    return js_round(base["cost"] * (0.7 + 0.25 * cell["level"]))


def apply_deploy(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal deploy move."""
    slot_index = require_integer(move.get("slot"), "slot")
    assert 0 <= slot_index < len(state["slots"]), "slot index out of range"
    slot = state["slots"][slot_index]
    assert slot["cell"] is None, "slot is occupied"
    kind = move.get("cell")
    assert kind in CELL_TYPES, "unknown cell type"
    cost = CELL_TYPES[kind]["cost"]
    assert state["budget"] >= cost, "not enough budget"
    state["budget"] -= cost
    slot["cell"] = {"type": kind, "level": 1, "invested": cost}


def apply_reinforce(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal reinforce move."""
    slot_index = require_integer(move.get("slot"), "slot")
    assert 0 <= slot_index < len(state["slots"]), "slot index out of range"
    cell = state["slots"][slot_index]["cell"]
    assert cell is not None, "slot is empty"
    assert cell["level"] < MAX_LEVEL, "cell is at maximum level"
    cost = reinforce_cost(cell)
    assert state["budget"] >= cost, "not enough budget"
    state["budget"] -= cost
    cell["level"] += 1
    cell["invested"] += cost


def apply_recall(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal recall move."""
    slot_index = require_integer(move.get("slot"), "slot")
    assert 0 <= slot_index < len(state["slots"]), "slot index out of range"
    slot = state["slots"][slot_index]
    assert slot["cell"] is not None, "slot is empty"
    state["budget"] += math.floor(slot["cell"]["invested"] * RECALL_FACTOR)
    slot["cell"] = None


def apply_soothe(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal soothe move."""
    segment = require_integer(move.get("segment"), "segment")
    assert 0 <= segment < len(state["inflammation"]), "segment out of range"
    requested = require_integer(move.get("amount"), "amount")
    assert requested > 0, "soothe amount must be positive"
    amount = min(requested, state["inflammation"][segment])
    assert amount > 0, "segment has no inflammation"
    cost = amount * SOOTHE_COST
    assert state["budget"] >= cost, "not enough budget"
    state["budget"] -= cost
    state["inflammation"][segment] -= amount


def spawn_wave(scenario: dict[str, Any], wave_index: int) -> tuple[list[dict[str, Any]], float, int]:
    """Expand scenario wave groups into deterministic pathogen instances."""
    wave = scenario["waves"][wave_index]
    hp_scale = wave.get("hp_scale", 1)
    units: list[dict[str, Any]] = []
    unit_id = 0
    for group in wave["groups"]:
        base = PATHOGENS[group["type"]]
        for count in range(group["count"]):
            units.append(
                {
                    "id": unit_id,
                    "type": group["type"],
                    "position": 0,
                    "hp": js_round(base["hp"] * hp_scale),
                    "spawn_tick": count * group["interval"],
                    "spawned": False,
                    "alive": True,
                    "attached": False,
                    "split_clock": base.get("split_interval", 0),
                }
            )
            unit_id += 1
    return units, hp_scale, unit_id


def choose_target(
    slot: dict[str, Any],
    stats: dict[str, Any],
    units: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Choose the covered pathogen nearest the organ, tie broken by id."""
    candidates = [
        unit
        for unit in units
        if unit["spawned"]
        and unit["alive"]
        and abs(slot["position"] - unit["position"]) <= stats["range"]
    ]
    candidates.sort(key=lambda unit: (-unit["position"], unit["id"]))
    return candidates[0] if candidates else None


def damage_unit(
    unit: dict[str, Any],
    damage: int,
    cell_type: str,
    report: dict[str, int],
    memory_gain: dict[str, bool],
) -> None:
    """Damage one pathogen and account for a kill."""
    if not unit["alive"]:
        return
    unit["hp"] -= damage
    if unit["hp"] <= 0:
        unit["alive"] = False
        report["kills"] += 1
        report["bounty"] += PATHOGENS[unit["type"]]["bounty"]
        if counters(cell_type, unit["type"]):
            memory_gain[cell_type] = True


def fire_cell(
    state: dict[str, Any],
    slot: dict[str, Any],
    stats: dict[str, Any],
    target: dict[str, Any],
    report: dict[str, int],
    memory_gain: dict[str, bool],
) -> None:
    """Resolve one cell shot including inflammation and parasite evasion."""
    cell_type = slot["cell"]["type"]
    bonus = 1 + MEMORY_STEP * state["memory"][cell_type]
    damage = max(1, js_round(stats["damage"] * stats["multipliers"][target["type"]] * bonus))
    if target["type"] == "parasite" and cell_type != "phagocyte":
        damage = max(1, math.floor(damage * PARASITE_EVASION))
    damage_unit(target, damage, cell_type, report, memory_gain)
    if stats["inflammation"] > 0:
        state["inflammation"][slot["position"]] += stats["inflammation"]
        report["inflammation_added"] += stats["inflammation"]


def resolve_wave(scenario: dict[str, Any], state: dict[str, Any]) -> None:
    """Replay one complete deterministic pathogen wave."""
    units, hp_scale, next_id = spawn_wave(scenario, state["wave"])
    guns = [
        {"stats": cell_stats(slot["cell"]), "cooldown": 0, "disabled": 0}
        if slot["cell"]
        else None
        for slot in state["slots"]
    ]
    report = {
        "kills": 0,
        "bounty": 0,
        "organ_damage": 0,
        "leaks": 0,
        "inflammation_added": 0,
    }
    memory_gain = {"antibody": False, "phagocyte": False, "cytotoxic": False}

    for _tick in range(TICK_CAP):
        if not any(not unit["spawned"] or unit["alive"] for unit in units):
            break
        if state["status"] != "active":
            break
        for unit in units:
            if not unit["spawned"] and unit["spawn_tick"] <= _tick:
                unit["spawned"] = True
        for gun in guns:
            if gun and gun["disabled"] > 0:
                gun["disabled"] -= 1
        for unit in units:
            if unit["type"] != "virus" or not unit["spawned"] or not unit["alive"] or unit["attached"]:
                continue
            best_index = -1
            best_gap = math.inf
            for index in range(len(state["slots"])):
                gun = guns[index]
                if gun is None or gun["disabled"] > 0:
                    continue
                gap = abs(state["slots"][index]["position"] - unit["position"])
                if gap <= 1 and gap < best_gap:
                    best_gap = gap
                    best_index = index
            if best_index >= 0:
                guns[best_index]["disabled"] = PATHOGENS["virus"]["disable"]
                unit["attached"] = True
        original_count = len(units)
        for index in range(original_count):
            unit = units[index]
            if unit["type"] != "bacteria" or not unit["spawned"] or not unit["alive"]:
                continue
            unit["split_clock"] -= 1
            if unit["split_clock"] <= 0:
                unit["split_clock"] = PATHOGENS["bacteria"]["split_interval"]
                if len(units) < MAX_POPULATION:
                    units.append(
                        {
                            "id": next_id,
                            "type": "bacteria",
                            "position": unit["position"],
                            "hp": js_round(PATHOGENS["bacteria"]["hp"] * hp_scale),
                            "spawn_tick": _tick,
                            "spawned": True,
                            "alive": True,
                            "attached": False,
                            "split_clock": PATHOGENS["bacteria"]["split_interval"],
                        }
                    )
                    next_id += 1
        for index in range(len(state["slots"])):
            gun = guns[index]
            if gun is None or gun["disabled"] > 0:
                continue
            if gun["cooldown"] > 0:
                gun["cooldown"] -= 1
                continue
            target = choose_target(state["slots"][index], gun["stats"], units)
            if target is None:
                continue
            fire_cell(state, state["slots"][index], gun["stats"], target, report, memory_gain)
            gun["cooldown"] = gun["stats"]["cooldown"]
        for unit in units:
            if not unit["spawned"] or not unit["alive"]:
                continue
            base = PATHOGENS[unit["type"]]
            if base.get("drain"):
                state["organ"]["integrity"] -= base["drain"]
                report["organ_damage"] += base["drain"]
            unit["position"] += base["speed"]
            if unit["position"] >= scenario["vessel_length"]:
                unit["alive"] = False
                state["organ"]["integrity"] -= base["organ_damage"]
                report["organ_damage"] += base["organ_damage"]
                report["leaks"] += 1
            if state["organ"]["integrity"] <= 0:
                state["organ"]["integrity"] = 0
                state["status"] = "complete"
                state["end_reason"] = "organ_failure"
                break

    if state["status"] == "active":
        for segment in range(len(state["inflammation"])):
            over = max(0, state["inflammation"][segment] - INFLAMMATION_TOLERANCE)
            if over > 0:
                state["organ"]["integrity"] -= over
                report["organ_damage"] += over
        if state["organ"]["integrity"] <= 0:
            state["organ"]["integrity"] = 0
            state["status"] = "complete"
            state["end_reason"] = "organ_failure"

    for cell_type in ("antibody", "phagocyte", "cytotoxic"):
        if memory_gain[cell_type]:
            state["memory"][cell_type] = min(MEMORY_CAP, state["memory"][cell_type] + 1)

    state["cleared"] += report["kills"]
    state["budget"] += report["bounty"]
    state["score"] += 100 + report["kills"] * 3
    state["leaks"] += report["leaks"]
    state["wave"] += 1
    if state["status"] == "active" and state["wave"] >= len(scenario["waves"]):
        state["status"] = "complete"
        state["end_reason"] = "pathogen_cleared"
        state["score"] += (
            state["organ"]["integrity"] * 2
            + state["budget"]
            + (state["memory"]["antibody"] + state["memory"]["phagocyte"] + state["memory"]["cytotoxic"]) * 5
        )
    elif state["status"] == "active":
        for segment in range(len(state["inflammation"])):
            state["inflammation"][segment] = math.floor(state["inflammation"][segment] / 2)
        state["budget"] += scenario["between_wave_budget"]


def apply_move(scenario: dict[str, Any], state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one journal move with the independent verifier rules."""
    assert state["status"] == "active", "move follows completed scenario"
    action = move.get("action")
    if action == "deploy":
        apply_deploy(state, move)
    elif action == "reinforce":
        apply_reinforce(state, move)
    elif action == "recall":
        apply_recall(state, move)
    elif action == "soothe":
        apply_soothe(state, move)
    elif action == "advance":
        resolve_wave(scenario, state)
    else:
        raise AssertionError("unknown journal action")


def replay_scenario(scenario: dict[str, Any], moves: list[dict[str, Any]]) -> dict[str, Any]:
    """Replay the selected scenario's legal journal moves."""
    state = initial_state(scenario)
    for move in moves:
        if move["scenario_id"] == scenario["scenario_id"]:
            apply_move(scenario, state, move)
    return state
