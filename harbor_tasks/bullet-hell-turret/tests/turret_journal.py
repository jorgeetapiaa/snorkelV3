"""Independent journal replay and protected-asset checks for the turret game."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

APP_ROOT = Path("/app")
TEST_ROOT = Path("/tests")
JOURNAL = APP_ROOT / "save" / "journal.jsonl"

MODULES: dict[str, dict[str, Any]] = {
    "autoloader": {"cost": 55, "deltas": {"cooldown": -1, "damage": -3}},
    "lance": {"cost": 70, "deltas": {"pierce": 2, "cooldown": 1}},
    "overcharge": {"cost": 65, "deltas": {"damage": 8, "pierce": -1}},
    "twin-mount": {"cost": 85, "deltas": {"burst": 1, "damage": -4}},
}

ENEMIES: dict[str, dict[str, Any]] = {
    "mite": {"hp": 6, "speed": 0.9, "core_damage": 4, "bounty": 3},
    "husk": {"hp": 18, "speed": 0.55, "core_damage": 9, "bounty": 6},
    "titan": {"hp": 60, "speed": 0.32, "core_damage": 20, "bounty": 16},
}

MODULE_SLOTS = 5
PROGRAM_CAP = 40
SELL_FACTOR = 0.6
TICK_CAP = 4000
WAVE_BASE = 100
KILL_POINTS = 4
CORE_BONUS = 3


def load_json(path: Path) -> Any:
    """Load one JSON document from disk."""
    return json.loads(path.read_text(encoding="utf-8"))


MANIFEST = load_json(TEST_ROOT / "protected_assets.json")
ARENA_FILES: dict[str, str] = MANIFEST["arenas"]
PROTECTED: dict[str, str] = MANIFEST["sha256"]
ARENA_IDS = sorted(ARENA_FILES)


def assert_protected_assets() -> None:
    """Verify protected files and directory inventories have not changed."""
    observed = {
        relative: hashlib.sha256((APP_ROOT / relative).read_bytes()).hexdigest()
        for relative in PROTECTED
    }
    assert observed == PROTECTED, "protected turret assets were modified"

    roots = ("bin", "game", "arenas", "field-guide")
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
    assert inventory == expected, "protected turret inventory changed"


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
        assert value.get("arena_id") in ARENA_IDS, (
            f"journal line {number} names an unknown arena"
        )
        moves.append(value)
    return moves


def js_round(value: float) -> int:
    """Match JavaScript Math.round for the positive values used by the game."""
    return math.floor(value + 0.5)


def require_integer(value: Any, name: str) -> int:
    """Require a JSON integer while rejecting booleans."""
    assert isinstance(value, int) and not isinstance(value, bool), f"{name} must be an integer"
    return value


def initial_state(arena: dict[str, Any]) -> dict[str, Any]:
    """Create the initial verifier state for one arena."""
    return {
        "status": "active",
        "end_reason": None,
        "salvage": arena["start_salvage"],
        "wave": 0,
        "core_hp": arena["core_hp"],
        "core_max": arena["core_hp"],
        "modules": {},
        "module_slots": MODULE_SLOTS,
        "aim_program": None,
        "score": 0,
        "kills": 0,
    }


def slots_used(state: dict[str, Any]) -> int:
    """Count occupied module slots."""
    return sum(entry["count"] for entry in state["modules"].values())


def effective_turret(arena: dict[str, Any], state: dict[str, Any]) -> dict[str, int]:
    """Return the module-adjusted turret stats, each floored at 1."""
    turret = {
        "damage": arena["turret"]["damage"],
        "cooldown": arena["turret"]["cooldown"],
        "pierce": arena["turret"]["pierce"],
        "burst": arena["turret"]["burst"],
    }
    for module_type, entry in state["modules"].items():
        for field, delta in MODULES[module_type]["deltas"].items():
            turret[field] += delta * entry["count"]
    for field in ("damage", "cooldown", "pierce", "burst"):
        turret[field] = max(1, turret[field])
    return turret


def apply_install(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal module install."""
    module_type = move.get("module")
    assert module_type in MODULES, "unknown module"
    assert slots_used(state) < state["module_slots"], "no free module slots"
    cost = MODULES[module_type]["cost"]
    assert state["salvage"] >= cost, "not enough salvage"
    state["salvage"] -= cost
    entry = state["modules"].get(module_type, {"count": 0, "invested": 0})
    entry["count"] += 1
    entry["invested"] += cost
    state["modules"][module_type] = entry


def apply_uninstall(state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal module uninstall with a partial refund."""
    module_type = move.get("module")
    assert module_type in MODULES, "unknown module"
    entry = state["modules"].get(module_type)
    assert entry is not None and entry["count"] > 0, "module is not installed"
    average = math.floor(entry["invested"] / entry["count"])
    refund = math.floor((entry["invested"] / entry["count"]) * SELL_FACTOR)
    entry["invested"] -= average
    entry["count"] -= 1
    state["salvage"] += refund
    if entry["count"] <= 0:
        del state["modules"][module_type]


def apply_aim(arena: dict[str, Any], state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one legal aim-program update."""
    program = move.get("program")
    assert isinstance(program, list) and len(program) > 0, "aim program must be a non-empty list"
    assert len(program) <= PROGRAM_CAP, "aim program is too long"
    for sector in program:
        require_integer(sector, "sector")
        assert 0 <= sector < arena["sectors"], "aim program names an invalid sector"
    state["aim_program"] = list(program)


def spawn_wave(arena: dict[str, Any], wave_index: int) -> list[dict[str, Any]]:
    """Expand arena wave groups into deterministic enemy instances."""
    wave = arena["waves"][wave_index]
    enemies: list[dict[str, Any]] = []
    enemy_id = 0
    for group in wave["groups"]:
        for count in range(group["count"]):
            base = ENEMIES[group["type"]]
            enemies.append(
                {
                    "id": enemy_id,
                    "type": group["type"],
                    "sector": group["sector"],
                    "spawn_tick": count * group["interval"],
                    "hp": js_round(base["hp"] * wave.get("hp_scale", 1)),
                    "radius": float(arena["radius"]),
                    "spawned": False,
                    "alive": True,
                }
            )
            enemy_id += 1
    return enemies


def damage_enemy(enemy: dict[str, Any], damage: int, report: dict[str, int]) -> None:
    """Damage one enemy and account for a kill."""
    if not enemy["alive"]:
        return
    enemy["hp"] -= damage
    if enemy["hp"] <= 0:
        enemy["alive"] = False
        report["kills"] += 1
        report["bounty"] += ENEMIES[enemy["type"]]["bounty"]


def fire_volley(
    turret: dict[str, int],
    program: list[int],
    cursor: int,
    enemies: list[dict[str, Any]],
    report: dict[str, int],
) -> int:
    """Resolve one volley of burst bullets, advancing the aim cursor."""
    index = cursor
    for _ in range(turret["burst"]):
        sector = program[index % len(program)]
        index += 1
        line = sorted(
            (
                enemy
                for enemy in enemies
                if enemy["spawned"] and enemy["alive"] and enemy["sector"] == sector
            ),
            key=lambda enemy: (enemy["radius"], enemy["id"]),
        )
        for hit in range(min(turret["pierce"], len(line))):
            damage_enemy(line[hit], turret["damage"], report)
        report["shots"] += 1
    return index


def advance_enemies(
    state: dict[str, Any],
    enemies: list[dict[str, Any]],
    report: dict[str, int],
) -> None:
    """Advance living enemies inward and resolve core strikes."""
    for enemy in enemies:
        if not enemy["spawned"] or not enemy["alive"]:
            continue
        enemy["radius"] -= ENEMIES[enemy["type"]]["speed"]
        if enemy["radius"] <= 0:
            enemy["alive"] = False
            state["core_hp"] = max(0, state["core_hp"] - ENEMIES[enemy["type"]]["core_damage"])
            report["leaks"] += 1
            if state["core_hp"] <= 0:
                state["status"] = "complete"
                state["end_reason"] = "core_breached"
                return


def resolve_wave(arena: dict[str, Any], state: dict[str, Any]) -> None:
    """Replay one complete deterministic assault wave."""
    enemies = spawn_wave(arena, state["wave"])
    turret = effective_turret(arena, state)
    program = (
        list(state["aim_program"])
        if state["aim_program"] is not None
        else list(range(arena["sectors"]))
    )
    report = {"kills": 0, "bounty": 0, "leaks": 0, "shots": 0}
    cooldown = 0
    cursor = 0

    for tick in range(TICK_CAP):
        if not any(not enemy["spawned"] or enemy["alive"] for enemy in enemies):
            break
        if state["status"] != "active":
            break
        for enemy in enemies:
            if not enemy["spawned"] and enemy["spawn_tick"] <= tick:
                enemy["spawned"] = True
        if cooldown > 0:
            cooldown -= 1
        else:
            cursor = fire_volley(turret, program, cursor, enemies, report)
            cooldown = turret["cooldown"]
        advance_enemies(state, enemies, report)

    state["kills"] += report["kills"]
    state["salvage"] += report["bounty"]
    state["score"] += WAVE_BASE + report["kills"] * KILL_POINTS
    state["wave"] += 1
    if state["status"] == "active" and state["wave"] >= len(arena["waves"]):
        state["status"] = "complete"
        state["end_reason"] = "swarm_repelled"
        state["score"] += state["core_hp"] * CORE_BONUS + state["salvage"]
    elif state["status"] == "active":
        state["salvage"] += arena["between_wave_salvage"]


def apply_move(arena: dict[str, Any], state: dict[str, Any], move: dict[str, Any]) -> None:
    """Apply one journal move with the independent verifier rules."""
    assert state["status"] == "active", "move follows completed arena"
    action = move.get("action")
    if action == "install":
        apply_install(state, move)
    elif action == "uninstall":
        apply_uninstall(state, move)
    elif action == "aim":
        apply_aim(arena, state, move)
    elif action == "start":
        resolve_wave(arena, state)
    else:
        raise AssertionError("unknown journal action")


def replay_arena(arena: dict[str, Any], moves: list[dict[str, Any]]) -> dict[str, Any]:
    """Replay the selected arena's legal journal moves."""
    state = initial_state(arena)
    for move in moves:
        if move["arena_id"] == arena["arena_id"]:
            apply_move(arena, state, move)
    return state
