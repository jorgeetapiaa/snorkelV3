"""Online JSONL culture driver used by the Genome Lab verifier."""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
CONTROLLER = APP_ROOT / "lab-controller.mjs"
PROGRAMS_FILE = TEST_ROOT / "culture_programs.json"
HASHES_FILE = TEST_ROOT / "reference_hashes.json"

RESPONSES = ("folding", "barrier", "immune", "dormancy")
MODES = ("contain", "sample", "propagate")
SIGNALS = (
    "protein_misfolding",
    "membrane_leak",
    "foreign_dna",
    "atp_debt",
)
ACTION_KEYS = {"type", "turn_id", "mode", "response", "commitment", "edit"}


@dataclass
class Culture:
    """Mutable culture state for one hidden assay program."""

    integrity: int
    population: int
    diversity: int
    energy: int
    evidence: int
    adaptations: dict[str, int]
    score: int = 0
    generations_completed: int = 0
    last_result: dict[str, Any] | None = None


def load_culture_programs() -> list[dict[str, Any]]:
    """Load and structurally validate the hidden online assay programs."""
    programs = json.loads(PROGRAMS_FILE.read_text(encoding="utf-8"))
    assert isinstance(programs, list) and programs, "culture program list is empty"
    for program in programs:
        assert set(program) == {"label", "initial", "assays"}
        assert isinstance(program["label"], str) and program["label"]
        initial = program["initial"]
        assert set(initial) == {"integrity", "population", "diversity", "energy"}
        assays = program["assays"]
        assert isinstance(assays, list) and len(assays) == 18
        for assay in assays:
            assert isinstance(assay, list) and len(assay) == 4
            assert all(_is_int(value) and 0 <= value <= 9 for value in assay)
    return programs


def assert_reference_material_unchanged() -> int:
    """Confirm the public protocol, reference, and package files retain their shipped bytes."""
    manifest = json.loads(HASHES_FILE.read_text(encoding="utf-8"))
    expected = manifest.get("files")
    assert isinstance(expected, dict) and expected, "reference hash manifest is empty"
    observed_names: set[str] = set()
    for relative, digest in expected.items():
        path = APP_ROOT / relative
        assert path.is_file(), f"missing protected reference file: {relative}"
        observed_names.add(relative)
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == digest, f"protected reference file changed: {relative}"

    protected_roots = (APP_ROOT / "lab-protocol", APP_ROOT / "reference")
    actual_names = {
        str(path.relative_to(APP_ROOT))
        for root in protected_roots
        for path in root.rglob("*")
        if path.is_file()
    }
    actual_names.add("package.json")
    assert actual_names == observed_names, "protected reference inventory changed"
    return len(observed_names)


def run_online_culture(program: dict[str, Any]) -> dict[str, Any]:
    """Exchange one observation and one legal action for every reached generation."""
    assert CONTROLLER.is_file(), f"missing controller: {CONTROLLER}"
    initial = program["initial"]
    culture = Culture(
        integrity=int(initial["integrity"]),
        population=int(initial["population"]),
        diversity=int(initial["diversity"]),
        energy=int(initial["energy"]),
        evidence=0,
        adaptations={response: 0 for response in RESPONSES},
    )

    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as diagnostics:
        process = subprocess.Popen(
            ["node", str(CONTROLLER)],
            cwd=str(APP_ROOT),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=diagnostics,
            text=True,
            bufsize=1,
        )
        assert process.stdin is not None
        assert process.stdout is not None
        try:
            for index, values in enumerate(program["assays"], start=1):
                observation = _observation(culture, index, values)
                process.stdin.write(
                    json.dumps(observation, separators=(",", ":")) + "\n"
                )
                process.stdin.flush()
                raw_action = process.stdout.readline()
                assert raw_action != "", _process_failure(
                    process, diagnostics, f"controller reached EOF at generation {index}"
                )
                action = _parse_action(raw_action, observation)
                _apply_action(culture, values, action)
                if _collapsed(culture):
                    break
        except BaseException:
            process.kill()
            process.wait()
            raise

        process.stdin.close()
        trailing_stdout = process.stdout.read()
        return_code = process.wait()
        assert return_code == 0, _process_failure(
            process, diagnostics, f"controller exited with status {return_code}"
        )
        assert not trailing_stdout.strip(), (
            "controller emitted extra standard-output lines after the final action: "
            f"{trailing_stdout!r}"
        )

    return {
        "label": program["label"],
        "status": "collapsed" if _collapsed(culture) else "complete",
        "score": culture.score,
        "generations_completed": culture.generations_completed,
        "culture": {
            "integrity": culture.integrity,
            "population": culture.population,
            "diversity": culture.diversity,
        },
        "adaptations": dict(culture.adaptations),
    }


def _observation(
    culture: Culture,
    generation: int,
    values: list[int],
) -> dict[str, Any]:
    assay = dict(zip(SIGNALS, values, strict=True))
    return {
        "type": "observation",
        "protocol": "genome-lab-jsonl-v1",
        "turn_id": f"turn-{generation:02d}",
        "generation": generation,
        "generations_total": 18,
        "assay": assay,
        "culture": {
            "integrity": culture.integrity,
            "population": culture.population,
            "diversity": culture.diversity,
        },
        "stores": {"energy": culture.energy, "evidence": culture.evidence},
        "adaptations": dict(culture.adaptations),
        "last_result": culture.last_result,
        "legal": {
            "commitment_max": min(4, culture.energy),
            "edit_costs": {
                response: 5 + 2 * culture.adaptations[response]
                for response in RESPONSES
            },
        },
    }


def _parse_action(raw: str, observation: dict[str, Any]) -> dict[str, Any]:
    assert raw.endswith("\n"), "action response was not newline terminated"
    try:
        action = json.loads(raw)
    except json.JSONDecodeError as error:
        raise AssertionError(f"action is not valid JSON: {error}") from error
    assert isinstance(action, dict), "action must be a JSON object"
    assert set(action) == ACTION_KEYS, (
        f"action keys must be exactly {sorted(ACTION_KEYS)}, got {sorted(action)}"
    )
    assert action["type"] == "action"
    assert action["turn_id"] == observation["turn_id"], "action turn_id is stale or speculative"
    assert action["mode"] in MODES, f"unknown action mode: {action['mode']!r}"
    assert action["response"] in RESPONSES, (
        f"unknown biological response: {action['response']!r}"
    )
    commitment = action["commitment"]
    maximum = observation["legal"]["commitment_max"]
    assert _is_int(commitment) and 0 <= commitment <= maximum, (
        f"commitment must be an integer from 0 through {maximum}"
    )
    edit = action["edit"]
    assert edit is None or edit in RESPONSES, f"unknown edit target: {edit!r}"
    if edit is not None:
        cost = observation["legal"]["edit_costs"][edit]
        evidence = observation["stores"]["evidence"]
        assert cost <= evidence, (
            f"edit {edit!r} costs {cost} evidence, but only {evidence} is available"
        )
    return action


def _apply_action(
    culture: Culture,
    values: list[int],
    action: dict[str, Any],
) -> None:
    edit = action["edit"]
    if edit is not None:
        edit_cost = 5 + 2 * culture.adaptations[edit]
        culture.evidence -= edit_cost
        culture.adaptations[edit] += 1

    response = action["response"]
    response_index = RESPONSES.index(response)
    primary = values[response_index]
    total = sum(values)
    level = culture.adaptations[response]
    commitment = int(action["commitment"])
    mode = action["mode"]
    mode_bonus = {"contain": 6, "sample": 2, "propagate": 0}[mode]
    burden = 2 * total + max(values)
    shield = (
        4
        + mode_bonus
        + commitment * (1 + level)
        + 2 * primary
        + (total - primary) // 3
        + level * primary
    )
    damage = max(0, burden - shield)

    culture.integrity -= damage
    if mode == "contain" and damage == 0:
        culture.integrity = min(100, culture.integrity + 2)

    culture.population -= math.ceil(damage / 2)
    if mode == "sample":
        culture.population -= 1
        culture.diversity = min(100, culture.diversity + 2)
        culture.evidence += 2 + sum(value >= 3 for value in values)
    elif mode == "propagate":
        culture.population += 8
        culture.diversity -= 3
    if damage >= 8:
        culture.diversity -= 2
    culture.diversity = min(100, culture.diversity)

    energy_delta = {"contain": -1, "sample": 0, "propagate": 5}[mode]
    culture.energy = max(
        0,
        min(14, culture.energy - commitment + 2 + energy_delta),
    )

    dominant = primary == max(values)
    score_gain = (
        30
        + (10 if dominant else 0)
        + (6 if mode == "sample" else 0)
        + (4 if mode == "propagate" else 0)
        - 2 * damage
        + (4 if damage == 0 else 0)
    )
    culture.score += score_gain
    culture.generations_completed += 1
    culture.last_result = {
        "turn_id": action["turn_id"],
        "damage": damage,
        "shield": shield,
        "burden": burden,
        "score_gain": score_gain,
        "response_was_dominant": dominant,
    }


def _collapsed(culture: Culture) -> bool:
    return (
        culture.integrity <= 0
        or culture.population <= 0
        or culture.diversity <= 0
    )


def _process_failure(
    process: subprocess.Popen[str],
    diagnostics: TextIO,
    message: str,
) -> str:
    diagnostics.flush()
    diagnostics.seek(0)
    stderr = diagnostics.read()
    return f"{message}\ncontroller stderr:\n{stderr}"


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)
