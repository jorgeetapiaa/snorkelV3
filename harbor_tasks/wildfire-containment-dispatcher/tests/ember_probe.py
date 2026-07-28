"""Independent verifier-side simulation for hidden wildfire incidents."""

from __future__ import annotations

import hashlib
import json
import os
import pwd
import shutil
import subprocess
import tempfile
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
CONTROLLER = APP_ROOT / "breakline-controller.mjs"
NOBODY = pwd.getpwnam("nobody")


@dataclass(frozen=True)
class IncidentCase:
    """One verifier-owned burn-day and its victory requirements."""

    path: Path
    label: str
    required_holds: int
    minimum_score: int


def load_json(path: Path) -> dict[str, Any]:
    """Load one JSON object from disk."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict), f"{path} must contain a JSON object"
    return payload


def _manifest(path: Path) -> dict[str, str]:
    payload = load_json(path).get("sha256")
    assert isinstance(payload, dict) and payload, f"{path} has no digests"
    return dict(payload)


PROTECTED_DIGESTS = _manifest(TEST_ROOT / "protected_assets.json")
INCIDENT_DIGESTS = _manifest(TEST_ROOT / "incident_digests.json")


def _assert_digests(root: Path, expected: dict[str, str], label: str) -> None:
    observed = {
        relative: hashlib.sha256((root / relative).read_bytes()).hexdigest()
        for relative in expected
    }
    assert observed == expected, f"{label} files were modified"


def assert_protected_board() -> None:
    """Verify the published engine, protocol, handbook, and practice burn-days."""
    _assert_digests(APP_ROOT, PROTECTED_DIGESTS, "protected breakline board")
    roots = [
        "emberline",
        "tools",
        "incident-protocol",
        "field-guide",
        "burn-days",
        "examples",
    ]
    observed = {
        str(path.relative_to(APP_ROOT)): (
            "symlink" if path.is_symlink() else "directory" if path.is_dir() else "file"
        )
        for root in roots
        for path in (APP_ROOT / root).rglob("*")
    }
    expected = {path: "file" for path in set(PROTECTED_DIGESTS) - {"package.json"}}
    assert observed == expected, "protected breakline inventory changed"


def assert_hidden_incidents() -> None:
    """Verify verifier-owned incident fixtures retain their original bytes."""
    _assert_digests(TEST_ROOT, INCIDENT_DIGESTS, "hidden incident")


def load_incidents() -> list[IncidentCase]:
    """Load hidden incidents in stable filename order."""
    cases: list[IncidentCase] = []
    for path in sorted((TEST_ROOT / "incidents").glob("*.json")):
        incident = load_json(path)
        cases.append(
            IncidentCase(
                path=path,
                label=str(incident["incident_id"]),
                required_holds=int(incident["required_holds"]),
                minimum_score=int(incident["minimum_score"]),
            )
        )
    assert len(cases) >= 3, "hidden incident set is incomplete"
    return cases


def assert_controller_exists() -> None:
    """Verify the required breakline controller file exists."""
    assert CONTROLLER.is_file(), "missing /app/breakline-controller.mjs"


def _drop_privileges() -> None:
    if os.geteuid() != 0:
        return
    os.setgroups([])
    os.setgid(NOBODY.pw_gid)
    os.setuid(NOBODY.pw_uid)


def _closed(value: object, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise AssertionError(f"{label} must contain exactly {sorted(keys)}")
    return value


def _held(cells: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return [cell for cell in cells.values() if cell["structure"] > 0 and cell["status"] != "black"]


def _lost(cells: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return [cell for cell in cells.values() if cell["structure"] > 0 and cell["status"] == "black"]


def _score(state: dict[str, Any]) -> int:
    score = 0
    for cell in _held(state["cells"]):
        score += cell["structure"] * 110
    for cell in _lost(state["cells"]):
        score -= cell["structure"] * 90
    for cell in state["cells"].values():
        if cell["status"] in {"clear", "break"}:
            score += 4
        if cell["status"] == "black" and cell["structure"] == 0:
            score += 1
    resources = state["resources"]
    score += resources["water"] + resources["reserve_water"]
    score += max(0, resources["heat_limit"] - resources["heat"]) * 2
    score += resources["line_charges"] * 6
    return score


def _create_state(incident: dict[str, Any]) -> dict[str, Any]:
    cells = {
        cell["id"]: {
            "id": cell["id"],
            "fuel": cell["fuel"],
            "structure": cell["structure"],
            "neighbors": list(cell["neighbors"]),
            "status": "clear",
            "intensity": 0,
            "burn_left": 0,
        }
        for cell in incident["cells"]
    }
    state = {
        "incident": incident,
        "turn": 0,
        "resources": dict(incident["resources"]),
        "cells": cells,
        "weather": None,
        "failed": None,
    }
    _prepare_turn(state)
    return state


def _prepare_turn(state: dict[str, Any]) -> None:
    event = state["incident"]["events"][state["turn"]]
    state["weather"] = deepcopy(event["weather"])
    for ignition in event["ignitions"]:
        cell = state["cells"][ignition["cell"]]
        if cell["status"] == "clear":
            cell["status"] = "burning"
            cell["intensity"] = ignition["intensity"]
            cell["burn_left"] = cell["fuel"]
        elif cell["status"] == "burning":
            cell["intensity"] = max(cell["intensity"], ignition["intensity"])


def _observation(state: dict[str, Any]) -> dict[str, Any]:
    incident = state["incident"]
    return {
        "type": "ember_observation",
        "turn_id": f"{incident['incident_id']}:{state['turn']}",
        "turn": state["turn"],
        "total_turns": incident["turns"],
        "incident_id": incident["incident_id"],
        "weather": deepcopy(state["weather"]),
        "resources": dict(state["resources"]),
        "spread_threshold": incident["spread_threshold"],
        "cells": [deepcopy(cell) for cell in state["cells"].values()],
        "held": len(_held(state["cells"])),
        "lost": len(_lost(state["cells"])),
        "required_holds": incident["required_holds"],
        "minimum_score": incident["minimum_score"],
        "score": _score(state),
    }


def _apply_action(state: dict[str, Any], raw_action: object) -> None:
    assert state["failed"] is None
    action = _closed(raw_action, {"type", "turn_id", "drop", "cut", "crew"}, "action")
    assert action["type"] == "desk_action"
    assert action["turn_id"] == f"{state['incident']['incident_id']}:{state['turn']}"
    drop = _closed(action["drop"], {"cell", "intensity"}, "drop")
    cut = _closed(action["cut"], {"cell"}, "cut")
    assert isinstance(drop["intensity"], int) and not isinstance(drop["intensity"], bool)
    assert 0 <= drop["intensity"] <= 3
    if drop["intensity"] == 0:
        assert drop["cell"] is None
    else:
        assert drop["cell"] in state["cells"]
    if cut["cell"] is not None:
        assert cut["cell"] in state["cells"]
    assert action["crew"] in {"cool_tank", "reload", "service_line", "watch"}

    resources = state["resources"]
    if drop["intensity"] > 0:
        assert resources["water"] >= drop["intensity"]
        target = state["cells"][drop["cell"]]
        assert target["status"] == "burning"
        resources["water"] -= drop["intensity"]
        resources["heat"] += drop["intensity"]
        target["burn_left"] -= drop["intensity"] * 2
        target["intensity"] = max(1, target["intensity"] - 1)
        if target["burn_left"] <= 0:
            target["status"] = "clear"
            target["intensity"] = 0
            target["burn_left"] = 0

    if cut["cell"] is not None:
        assert resources["line_charges"] >= 1
        target = state["cells"][cut["cell"]]
        assert target["status"] == "clear"
        resources["line_charges"] -= 1
        target["status"] = "break"

    if action["crew"] == "cool_tank":
        resources["heat"] = max(0, resources["heat"] - 5)
    elif action["crew"] == "reload":
        amount = min(
            5,
            resources["reserve_water"],
            resources["water_capacity"] - resources["water"],
        )
        resources["reserve_water"] -= amount
        resources["water"] += amount
    elif action["crew"] == "service_line":
        resources["line_charges"] = min(
            resources["line_capacity"],
            resources["line_charges"] + 1,
        )

    if resources["heat"] > resources["heat_limit"]:
        state["failed"] = "desk_overwhelmed"
        return

    for cell in state["cells"].values():
        if cell["status"] != "burning":
            continue
        cell["burn_left"] -= 1
        if cell["burn_left"] <= 0:
            cell["status"] = "black"
            cell["intensity"] = 0
            cell["burn_left"] = 0

    weather = state["weather"]
    pending: list[tuple[str, int]] = []
    for cell in state["cells"].values():
        if cell["status"] != "burning":
            continue
        for neighbor_id in cell["neighbors"]:
            neighbor = state["cells"][neighbor_id]
            if neighbor["status"] != "clear":
                continue
            pressure = weather["dryness"] + cell["intensity"]
            if weather["wind_to"] == neighbor_id:
                pressure += weather["wind_force"]
            if pressure >= state["incident"]["spread_threshold"]:
                pending.append(
                    (neighbor_id, max(1, 1 + weather["dryness"] // 2)),
                )
    for neighbor_id, intensity in pending:
        neighbor = state["cells"][neighbor_id]
        if neighbor["status"] == "clear":
            neighbor["status"] = "burning"
            neighbor["intensity"] = intensity
            neighbor["burn_left"] = neighbor["fuel"]

    state["turn"] += 1
    if state["turn"] < state["incident"]["turns"]:
        _prepare_turn(state)


def _result(state: dict[str, Any]) -> dict[str, Any]:
    held = len(_held(state["cells"]))
    lost = len(_lost(state["cells"]))
    score = _score(state)
    incident = state["incident"]
    if state["failed"]:
        return {
            "status": "failed",
            "end_reason": state["failed"],
            "held": held,
            "lost": lost,
            "score": score,
            "incident_id": incident["incident_id"],
        }
    assert state["turn"] >= incident["turns"]
    won = held >= incident["required_holds"] and score >= incident["minimum_score"]
    return {
        "status": "complete" if won else "failed",
        "end_reason": "fire_held" if won else "fire_escaped",
        "held": held,
        "lost": lost,
        "required_holds": incident["required_holds"],
        "minimum_score": incident["minimum_score"],
        "score": score,
        "incident_id": incident["incident_id"],
    }


def replay_incident(case: IncidentCase) -> dict[str, Any]:
    """Drive the controller online and independently apply each desk action."""
    protected = dict(PROTECTED_DIGESTS)
    incidents = dict(INCIDENT_DIGESTS)
    assert_protected_board()
    assert_hidden_incidents()
    incident = load_json(case.path)
    TEST_ROOT.chmod(0o700)
    with tempfile.TemporaryDirectory(prefix="breakline-controller-") as temp_dir:
        temp_root = Path(temp_dir)
        sandbox = temp_root / "app"
        shutil.copytree(APP_ROOT, sandbox, symlinks=True)
        temp_root.chmod(0o755)
        for path in [sandbox, *sandbox.rglob("*")]:
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() else 0o644)

        host = subprocess.Popen(
            ["node", str(sandbox / CONTROLLER.name)],
            cwd=sandbox,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            preexec_fn=_drop_privileges,
        )
        assert host.stdin is not None
        assert host.stdout is not None

        state = _create_state(incident)
        try:
            while state["turn"] < incident["turns"] and state["failed"] is None:
                observation = _observation(state)
                host.stdin.write(f"{json.dumps(observation)}\n")
                host.stdin.flush()
                line = host.stdout.readline()
                assert line, f"controller produced no action\n{host.stderr.read()}"
                action = json.loads(line)
                _apply_action(state, action)
            host.stdin.close()
            stderr = host.stderr.read() if host.stderr else ""
            code = host.wait()
            assert code == 0, f"controller exited {code}\n{stderr}"
        finally:
            if host.poll() is None:
                host.kill()
                host.wait()

    try:
        return _result(state)
    finally:
        _assert_digests(APP_ROOT, protected, "protected breakline board")
        _assert_digests(TEST_ROOT, incidents, "hidden incident")
