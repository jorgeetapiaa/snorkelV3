"""Utilities for compiling and replaying hidden limited-forge campaigns."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

APP = Path("/app")
TESTS = Path("/tests")
ENTRYPOINT = APP / "forge-plan.mjs"
FINGERPRINTS = TESTS / "engine-fingerprints.json"

ELEMENTS = ("fire", "frost", "storm")
CASE_BLUEPRINTS = (
    {
        "scenario_id": "cobalt-switchback",
        "bouts": 8,
        "forge_limit": 2,
        "mage": (290, 8, 12, 13, 6),
        "recover": 0.34,
        "weaknesses": "ffsrssrf",
        "offset": 3,
    },
    {
        "scenario_id": "brass-crosswind",
        "bouts": 8,
        "forge_limit": 2,
        "mage": (290, 8, 12, 13, 6),
        "recover": 0.34,
        "weaknesses": "frffssrf",
        "offset": 11,
    },
    {
        "scenario_id": "violet-arch",
        "bouts": 10,
        "forge_limit": 4,
        "mage": (324, 12, 12, 14, 7),
        "recover": 0.36,
        "weaknesses": "frsssrfrff",
        "offset": 19,
    },
    {
        "scenario_id": "iron-aurora",
        "bouts": 10,
        "forge_limit": 3,
        "mage": (324, 12, 12, 14, 7),
        "recover": 0.36,
        "weaknesses": "fsrsffrfss",
        "offset": 27,
    },
)

WEAKNESS_CODE = {"f": "fire", "s": "storm", "r": "frost"}


def _digest(path: Path) -> str:
    content = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    normalized = f"{content.rstrip(chr(10))}\n".encode()
    return hashlib.sha256(normalized).hexdigest()


def assert_engine_fingerprints() -> int:
    expected = json.loads(FINGERPRINTS.read_text(encoding="utf-8"))["files"]
    observed_paths = sorted((APP / "src" / "arena").glob("*.mjs")) + [APP / "package.json"]
    observed = {str(path.relative_to(APP)): _digest(path) for path in observed_paths}
    assert observed == expected, "arena engine files differ from the protected fingerprint set"
    return len(observed)


def _resistance_map(weakness: str, bout: int, offset: int) -> dict[str, float]:
    weak_index = ELEMENTS.index(weakness)
    resistant = ELEMENTS[(weak_index + 1 + ((bout + offset) % 2)) % len(ELEMENTS)]
    values = {element: 1.0 for element in ELEMENTS}
    values[weakness] = 1.5
    values[resistant] = 0.5
    return values


def build_hidden_scenario(blueprint: dict[str, Any]) -> dict[str, Any]:
    hp_max, armor, speed, mana_max, mana_regen = blueprint["mage"]
    harder = blueprint["bouts"] == 10
    roster = []
    for index, code in enumerate(blueprint["weaknesses"]):
        bout = index + 1
        weakness = WEAKNESS_CODE[code]
        base_hp = (131 if harder else 117) + (23 if harder else 21) * index
        variation = (((index + 3) * blueprint["offset"]) % 17) - 8
        roster.append(
            {
                "bout": bout,
                "name": f"Masked challenger {bout}",
                "hp": round(base_hp * (1 + variation / 100)),
                "armor": round((5 if harder else 4) + (1.5 if harder else 1.1) * index),
                "speed": (9 + ((index * 5 + blueprint["offset"]) % (7 if harder else 6))),
                "resist": _resistance_map(weakness, bout, blueprint["offset"]),
                "attack_power": round((18 if harder else 17) + (2.9 if harder else 2.6) * index),
                "attack_cooldown": 1,
                "bounty": (140 if harder else 120) + (30 if harder else 25) * index,
            }
        )
    return {
        "scenario_id": blueprint["scenario_id"],
        "mage": {
            "hp_max": hp_max,
            "armor": armor,
            "speed": speed,
            "mana_max": mana_max,
            "mana_regen": mana_regen,
        },
        "recover_fraction": blueprint["recover"],
        "forge_rules": {
            "book_size": 4,
            "max_mods": 2,
            "round_cap": 28,
            "forge_limit": blueprint["forge_limit"],
        },
        "roster": roster,
    }


def compile_schedule(scenario: dict[str, Any]) -> dict[str, Any]:
    completed = subprocess.run(
        ["node", str(ENTRYPOINT)],
        input=json.dumps(scenario),
        text=True,
        capture_output=True,
        cwd=APP,
        check=False,
    )
    assert completed.returncode == 0, (
        f"compiler failed for {scenario['scenario_id']}:\n{completed.stderr}"
    )
    assert completed.stdout.strip(), "compiler produced no stdout JSON"
    try:
        schedule = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise AssertionError(f"compiler stdout is not one JSON document: {error}") from error
    assert set(schedule) == {"scenario_id", "schedule"}, "output must match the schedule schema"
    assert schedule["scenario_id"] == scenario["scenario_id"], "scenario_id was not copied unchanged"
    assert len(schedule["schedule"]) == len(scenario["roster"])
    for bout, entry in enumerate(schedule["schedule"], start=1):
        assert set(entry) == {"bout", "book"} and entry["bout"] == bout
        if entry["book"] is None:
            continue
        assert 1 <= len(entry["book"]) <= scenario["forge_rules"]["book_size"]
        for spell in entry["book"]:
            assert set(spell) == {"base", "mods"}, "spell must contain exactly base and mods"
    return schedule


def replay_compiled_schedule(
    scenario: dict[str, Any], schedule: dict[str, Any]
) -> dict[str, Any]:
    replay_program = """
import { replaySchedule } from "/app/src/arena/gauntlet-replay.mjs";
let input = "";
for await (const chunk of process.stdin) input += chunk;
const payload = JSON.parse(input);
process.stdout.write(JSON.stringify(replaySchedule(payload.scenario, payload.schedule)));
"""
    completed = subprocess.run(
        ["node", "--input-type=module", "--eval", replay_program],
        input=json.dumps({"scenario": scenario, "schedule": schedule}),
        text=True,
        capture_output=True,
        cwd=APP,
        check=False,
    )
    assert completed.returncode == 0, f"engine rejected schedule:\n{completed.stderr}"
    return json.loads(completed.stdout)
