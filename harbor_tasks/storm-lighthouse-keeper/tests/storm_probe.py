"""Independent verifier-side simulation for procedurally generated voyages."""

from __future__ import annotations

import hashlib
import json
import os
import pwd
import random
import shutil
import subprocess
import tempfile
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from storm_generator import generate_voyage
from storm_solver import REFERENCE_BEAM_WIDTH, choose_action

APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
CONTROLLER = APP_ROOT / "lighthouse-controller.mjs"
NOBODY = pwd.getpwnam("nobody")

VOYAGE_COUNT = 5
MAX_GENERATION_ATTEMPTS = 800
SCORE_FLOOR_RATIO = 0.8
STRUCTURE_MARGIN = 3


@dataclass(frozen=True)
class VoyageCase:
    """One verifier-generated voyage and its victory requirements."""

    label: str
    required_saves: int
    minimum_score: int
    voyage: dict[str, Any] = field(repr=False)


def load_json(path: Path) -> dict[str, Any]:
    """Load one JSON object from disk."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict), f"{path} must contain a JSON object"
    return payload


def _manifest(path: Path) -> dict[str, str]:
    payload = load_json(path).get("sha256")
    assert isinstance(payload, dict) and payload, f"{path} has no digests"
    assert all(isinstance(key, str) and isinstance(value, str) for key, value in payload.items())
    return dict(payload)


PROTECTED_DIGESTS = _manifest(TEST_ROOT / "protected_assets.json")


def _assert_digests(root: Path, expected: dict[str, str], label: str) -> None:
    observed: dict[str, str] = {}
    for relative_path in sorted(expected):
        path = root / relative_path
        assert path.is_file(), f"{label} is missing: {relative_path}"
        observed[relative_path] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert observed == expected, f"{label} files were modified"


def assert_protected_lighthouse() -> None:
    """Verify the published engine, protocol, handbook, and examples."""
    _assert_digests(APP_ROOT, PROTECTED_DIGESTS, "protected lighthouse")
    protected_roots = [
        "lighthouse",
        "tools",
        "keeper-protocol",
        "field-guide",
        "voyages",
        "examples",
    ]
    observed = {
        str(path.relative_to(APP_ROOT)): (
            "symlink" if path.is_symlink() else "directory" if path.is_dir() else "file"
        )
        for root in protected_roots
        for path in (APP_ROOT / root).rglob("*")
    }
    expected = {
        relative_path: "file"
        for relative_path in set(PROTECTED_DIGESTS) - {"package.json"}
    }
    assert observed == expected, "protected lighthouse file inventory changed"


def assert_controller_starts() -> None:
    """Verify the required controller file exists."""
    assert CONTROLLER.is_file(), "missing /app/lighthouse-controller.mjs"


def _integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _drop_controller_privileges() -> None:
    """Run untrusted controller code without verifier filesystem access."""
    os.setgroups([])
    os.setgid(NOBODY.pw_gid)
    os.setuid(NOBODY.pw_uid)


def _closed(value: object, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise AssertionError(f"{label} must contain exactly {sorted(keys)}")
    return value


def _shift(sectors: list[str], sector: str, amount: int) -> str:
    index = sectors.index(sector)
    return sectors[(index + amount) % len(sectors)]


def _score(state: dict[str, Any]) -> int:
    score = sum(
        ship["priority"] * 120
        + max(0, ship["guidance"] - ship["required_guidance"]) * 2
        for ship in state["saved"]
    )
    score -= sum(ship["priority"] * 80 for ship in state["lost"])
    resources = state["resources"]
    score += resources["lens_integrity"] * 4
    score += resources["tower_integrity"] * 4
    score += resources["fuel"] + resources["reserve_fuel"]
    return score


def _observation(voyage: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "lighthouse_observation",
        "turn_id": f"{voyage['voyage_id']}:{state['turn']}",
        "turn": state["turn"],
        "total_turns": voyage["turns"],
        "voyage_id": voyage["voyage_id"],
        "sectors": list(voyage["sectors"]),
        "weather": deepcopy(state["weather"]),
        "resources": deepcopy(state["resources"]),
        "active_ships": deepcopy(state["active"]),
        "saved": len(state["saved"]),
        "lost": len(state["lost"]),
        "required_saves": voyage["required_saves"],
        "minimum_score": voyage["minimum_score"],
        "score": _score(state),
    }


def _prepare(voyage: dict[str, Any], state: dict[str, Any]) -> None:
    event = voyage["events"][state["turn"]]
    state["active"].extend(
        {**deepcopy(ship), "guidance": 0} for ship in event["arrivals"]
    )
    shift = event["weather"]["current_shift"]
    if shift:
        for ship in state["active"]:
            ship["sector"] = _shift(voyage["sectors"], ship["sector"], shift)
    state["weather"] = deepcopy(event["weather"])


def _apply(voyage: dict[str, Any], state: dict[str, Any], raw: object) -> None:
    action = _closed(raw, {"type", "turn_id", "beam", "horn", "crew"}, "action")
    assert action["type"] == "keeper_action", "action.type must be keeper_action"
    assert action["turn_id"] == f"{voyage['voyage_id']}:{state['turn']}", (
        "action.turn_id does not match the observation"
    )
    beam = _closed(action["beam"], {"sector", "intensity"}, "beam")
    intensity = beam["intensity"]
    assert _integer(intensity) and 0 <= intensity <= 3, "beam intensity must be 0 through 3"
    if intensity == 0:
        assert beam["sector"] is None, "a dark beam must use a null sector"
    else:
        assert beam["sector"] in voyage["sectors"], "beam names an unknown sector"

    resources = state["resources"]
    assert intensity <= resources["fuel"], "beam uses unavailable fuel"
    resources["fuel"] -= intensity
    if intensity:
        gain = intensity * max(1, 4 - state["weather"]["fog"])
        for ship in state["active"]:
            if ship["sector"] == beam["sector"]:
                ship["guidance"] += gain

    horn = action["horn"]
    assert horn is None or isinstance(horn, str), "horn must be a ship id or null"
    if horn is not None:
        targets = [ship for ship in state["active"] if ship["id"] == horn]
        assert len(targets) == 1, "horn names a ship that is not active"
        assert resources["horn_charges"] > 0 and resources["horn_cooldown"] == 0, (
            "horn is unavailable"
        )
        resources["horn_charges"] -= 1
        resources["horn_cooldown"] = 2
        targets[0]["guidance"] += 2 + state["weather"]["fog"]

    crew = action["crew"]
    jobs = {
        "cool_lens",
        "repair_lens",
        "brace_tower",
        "refuel",
        "service_horn",
        "watch",
    }
    assert crew in jobs, "crew action is unknown"
    braced = crew == "brace_tower"
    if crew == "cool_lens":
        resources["heat"] = max(0, resources["heat"] - 6)
    elif crew == "repair_lens":
        resources["lens_integrity"] = min(
            resources["lens_max"],
            resources["lens_integrity"] + 3,
        )
    elif crew == "refuel":
        amount = min(
            6,
            resources["reserve_fuel"],
            resources["fuel_capacity"] - resources["fuel"],
        )
        resources["reserve_fuel"] -= amount
        resources["fuel"] += amount
    elif crew == "service_horn":
        resources["horn_charges"] = min(
            resources["horn_capacity"],
            resources["horn_charges"] + 1,
        )

    resources["heat"] += intensity * 2 + state["weather"]["lightning"]
    if resources["heat"] > resources["heat_limit"]:
        resources["lens_integrity"] -= resources["heat"] - resources["heat_limit"]
        resources["heat"] = resources["heat_limit"]
    if intensity:
        resources["lens_integrity"] -= state["weather"]["lightning"]
    resources["tower_integrity"] -= max(
        0,
        state["weather"]["wind"] - 2 - (3 if braced else 0),
    )
    resources["horn_cooldown"] = max(0, resources["horn_cooldown"] - 1)
    assert resources["lens_integrity"] > 0, "lens shattered"
    assert resources["tower_integrity"] > 0, "tower fell"

    remaining: list[dict[str, Any]] = []
    for ship in state["active"]:
        ship["distance"] -= 1
        if ship["distance"] > 0:
            remaining.append(ship)
        elif ship["guidance"] >= ship["required_guidance"]:
            state["saved"].append(ship)
        else:
            state["lost"].append(ship)
    state["active"] = remaining
    state["turn"] += 1


def _fresh_state(voyage: dict[str, Any]) -> dict[str, Any]:
    resources = deepcopy(voyage["resources"])
    resources["horn_cooldown"] = 0
    return {
        "turn": 0,
        "resources": resources,
        "active": [],
        "saved": [],
        "lost": [],
        "weather": None,
    }


def _play_reference(voyage: dict[str, Any]) -> dict[str, Any] | None:
    """Drive the online reference controller through one full voyage.

    Returns the reference outcome, or None if the reference could not keep the
    lighthouse standing (an illegal or fatal turn), which marks the candidate
    voyage as too punishing to use.
    """
    state = _fresh_state(voyage)
    try:
        while state["turn"] < voyage["turns"]:
            _prepare(voyage, state)
            action = choose_action(_observation(voyage, state), REFERENCE_BEAM_WIDTH)
            _apply(voyage, state, action)
    except AssertionError:
        return None
    if state["active"]:
        return None
    return {
        "saved": len(state["saved"]),
        "lost": len(state["lost"]),
        "score": _score(state),
        "lens_integrity": state["resources"]["lens_integrity"],
        "tower_integrity": state["resources"]["tower_integrity"],
    }


def build_voyage_cases() -> list[VoyageCase]:
    """Generate a fresh set of winnable, opaque voyages for this run."""
    seed = int.from_bytes(os.urandom(8), "big")
    rng = random.Random(seed)
    print(f"generated storm voyage seed {seed}")
    cases: list[VoyageCase] = []
    attempts = 0
    while len(cases) < VOYAGE_COUNT:
        attempts += 1
        assert attempts <= MAX_GENERATION_ATTEMPTS, "could not generate winnable voyages"
        voyage = generate_voyage(rng)
        total_ships = sum(len(event["arrivals"]) for event in voyage["events"])
        voyage["required_saves"] = total_ships
        voyage["minimum_score"] = 0
        outcome = _play_reference(voyage)
        if outcome is None or outcome["saved"] < total_ships:
            continue
        # Only keep voyages the reference wins with a structural margin, well
        # clear of the solvability frontier, so a controller of comparable
        # quality reliably reproduces the win. The score floor stays below the
        # reference score to absorb small planning differences.
        if (
            outcome["lens_integrity"] < STRUCTURE_MARGIN
            or outcome["tower_integrity"] < STRUCTURE_MARGIN
        ):
            continue
        voyage["minimum_score"] = int(outcome["score"] * SCORE_FLOOR_RATIO)
        cases.append(
            VoyageCase(
                label=voyage["voyage_id"],
                required_saves=voyage["required_saves"],
                minimum_score=voyage["minimum_score"],
                voyage=voyage,
            )
        )
    return cases


def replay_voyage(case: VoyageCase) -> dict[str, Any]:
    """Drive the controller through one generated voyage using trusted dynamics."""
    protected = dict(PROTECTED_DIGESTS)
    assert_protected_lighthouse()
    voyage = deepcopy(case.voyage)
    state = _fresh_state(voyage)
    TEST_ROOT.chmod(0o700)
    with tempfile.TemporaryDirectory(prefix="lighthouse-player-") as temp_dir:
        temp_root = Path(temp_dir)
        sandbox = temp_root / "app"
        shutil.copytree(APP_ROOT, sandbox, symlinks=True)
        temp_root.chmod(0o755)
        for path in [sandbox, *sandbox.rglob("*")]:
            if path.is_symlink():
                continue
            path.chmod(0o755 if path.is_dir() else 0o644)
        sandbox_controller = sandbox / CONTROLLER.name
        process = subprocess.Popen(
            ["node", str(sandbox_controller)],
            cwd=sandbox,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            preexec_fn=_drop_controller_privileges,  # noqa: PLW1509
        )
        try:
            assert process.stdin is not None and process.stdout is not None
            while state["turn"] < voyage["turns"]:
                _prepare(voyage, state)
                process.stdin.write(json.dumps(_observation(voyage, state)) + "\n")
                process.stdin.flush()
                line = process.stdout.readline()
                assert line, "controller stopped before returning an action"
                try:
                    action = json.loads(line)
                except json.JSONDecodeError as error:
                    raise AssertionError("controller response is not one JSON line") from error
                _apply(voyage, state, action)
            assert not state["active"], "ships remain unresolved after the final turn"
            return {
                "status": "complete",
                "end_reason": (
                    "harbor_secure"
                    if len(state["saved"]) >= voyage["required_saves"]
                    else "ships_lost"
                ),
                "voyage_id": voyage["voyage_id"],
                "turn": state["turn"],
                "saved": len(state["saved"]),
                "lost": len(state["lost"]),
                "saved_ids": [ship["id"] for ship in state["saved"]],
                "lost_ids": [ship["id"] for ship in state["lost"]],
                "required_saves": voyage["required_saves"],
                "lens_integrity": state["resources"]["lens_integrity"],
                "tower_integrity": state["resources"]["tower_integrity"],
                "score": _score(state),
            }
        finally:
            if process.stdin is not None:
                process.stdin.close()
            process.terminate()
            _assert_digests(APP_ROOT, protected, "protected lighthouse")
            assert_protected_lighthouse()
