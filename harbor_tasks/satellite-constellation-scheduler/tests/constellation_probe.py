"""Independent verifier replay for hidden constellation campaigns."""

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
PLAYER = APP_ROOT / "constellation-player.mjs"
NOBODY = pwd.getpwnam("nobody")


@dataclass(frozen=True)
class MissionCase:
    """One hidden constellation campaign and its score floor."""

    path: Path
    label: str
    minimum_score: int
    mandatory_total: int


def load_json(path: Path) -> dict[str, Any]:
    """Load one JSON object."""
    value = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(value, dict), f"{path} must contain an object"
    return value


def _manifest(path: Path) -> dict[str, str]:
    value = load_json(path).get("sha256")
    assert isinstance(value, dict) and value
    return dict(value)


PROTECTED = _manifest(TEST_ROOT / "protected_assets.json")
MISSIONS = _manifest(TEST_ROOT / "mission_digests.json")


def _assert_digests(root: Path, expected: dict[str, str], label: str) -> None:
    observed = {
        relative: hashlib.sha256((root / relative).read_bytes()).hexdigest()
        for relative in expected
    }
    assert observed == expected, f"{label} files were modified"


def assert_protected_assets() -> None:
    """Verify all public game board files and their inventory."""
    _assert_digests(APP_ROOT, PROTECTED, "protected constellation assets")
    roots = ["constellation", "tools", "field-guide", "schemas", "campaigns"]
    observed = {
        str(path.relative_to(APP_ROOT)): (
            "symlink" if path.is_symlink() else "directory" if path.is_dir() else "file"
        )
        for root in roots
        for path in (APP_ROOT / root).rglob("*")
    }
    expected = {path: "file" for path in set(PROTECTED) - {"package.json"}}
    assert observed == expected, "protected constellation inventory changed"


def assert_hidden_missions() -> None:
    """Verify hidden campaign bytes remain unchanged."""
    _assert_digests(TEST_ROOT, MISSIONS, "hidden campaign")


def load_missions() -> list[MissionCase]:
    """Load hidden campaigns in deterministic order."""
    cases = []
    for path in sorted((TEST_ROOT / "missions").glob("*.json")):
        mission = load_json(path)
        mandatory = sum(1 for target in mission["targets"] if target["mandatory"])
        cases.append(
            MissionCase(
                path,
                str(mission["mission_id"]),
                int(mission["minimum_score"]),
                mandatory,
            )
        )
    assert len(cases) >= 3
    return cases


def assert_player_exists() -> None:
    """Verify the required constellation player module exists."""
    assert PLAYER.is_file(), "missing /app/constellation-player.mjs"


def _sort_packets(packets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        packets,
        key=lambda packet: (packet["deadline"], -packet["priority"], packet["target"]),
    )


def _create_state(mission: dict[str, Any]) -> dict[str, Any]:
    satellites = {
        sat["id"]: {
            "id": sat["id"],
            "battery": sat["battery"],
            "heat": sat["heat"],
            "storage": sat["storage"],
            "packets": [],
            "online": True,
        }
        for sat in mission["satellites"]
    }
    targets = {
        target["id"]: {
            **target,
            "status": "open",
            "quality": None,
            "holder": None,
        }
        for target in mission["targets"]
    }
    return {
        "mission": mission,
        "epoch": 0,
        "satellites": satellites,
        "targets": targets,
        "link_score": 0,
        "score": 0,
        "status": "active",
        "end_reason": None,
        "mandatory_downlinked": 0,
        "mandatory_total": sum(1 for target in targets.values() if target["mandatory"]),
    }


def _finalize_score(state: dict[str, Any]) -> None:
    battery_bonus = sum(sat["battery"] for sat in state["satellites"].values()) // 4
    state["score"] = state["link_score"] + battery_bonus


def _observe(state: dict[str, Any]) -> dict[str, Any]:
    mission = state["mission"]
    if state["epoch"] < mission["epochs"]:
        slot = mission["timeline"][state["epoch"]]
    else:
        slot = {"eclipse": [], "visibility": [], "contacts": [], "outages": []}
    return {
        "mission_id": mission["mission_id"],
        "epoch": state["epoch"],
        "epochs": mission["epochs"],
        "minimum_score": mission["minimum_score"],
        "caps": {
            "battery": mission["battery_cap"],
            "heat": mission["heat_cap"],
            "storage": mission["storage_cap"],
        },
        "rates": {
            "charge": mission["charge_rate"],
            "idle_drain": mission["idle_drain"],
            "radiate_cool": mission["radiate_cool"],
            "radiate_cost": mission["radiate_cost"],
            "image_cost": mission["image_cost"],
            "image_heat": mission["image_heat"],
            "downlink_cost": mission["downlink_cost"],
            "downlink_heat": mission["downlink_heat"],
        },
        "satellites": [
            {
                "id": sat["id"],
                "battery": sat["battery"],
                "heat": sat["heat"],
                "storage": sat["storage"],
                "online": sat["online"],
                "packets": deepcopy(sat["packets"]),
            }
            for sat in state["satellites"].values()
        ],
        "stations": deepcopy(mission["stations"]),
        "targets": [
            {
                "id": target["id"],
                "priority": target["priority"],
                "data_size": target["data_size"],
                "deadline": target["deadline"],
                "mandatory": target["mandatory"],
                "status": target["status"],
                "quality": target["quality"],
                "holder": target["holder"],
            }
            for target in state["targets"].values()
        ],
        "now": {
            "eclipse": list(slot["eclipse"]),
            "visibility": deepcopy(slot["visibility"]),
            "contacts": deepcopy(slot["contacts"]),
            "outages": list(slot["outages"]),
        },
        "timeline": deepcopy(mission["timeline"]),
        "score": state["score"],
        "link_score": state["link_score"],
        "status": state["status"],
        "end_reason": state["end_reason"],
        "mandatory_downlinked": state["mandatory_downlinked"],
        "mandatory_total": state["mandatory_total"],
    }


def _validate_assignments(raw: object, sat_ids: set[str]) -> list[dict[str, Any]]:
    assert isinstance(raw, dict) and set(raw) == {"assignments"}, "turn must contain only assignments"
    assignments = raw["assignments"]
    assert isinstance(assignments, list) and len(assignments) == len(sat_ids)
    seen: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(assignments):
        assert isinstance(item, dict), f"assignments[{index}] must be an object"
        assert "sat" in item and "mode" in item
        sat = item["sat"]
        mode = item["mode"]
        assert isinstance(sat, str) and sat in sat_ids
        assert sat not in seen, f"satellite {sat} assigned more than once"
        seen.add(sat)
        if mode in {"idle", "charge", "radiate"}:
            assert set(item) == {"sat", "mode"}
            normalized.append({"sat": sat, "mode": mode})
        elif mode == "image":
            assert set(item) == {"sat", "mode", "target"}
            assert isinstance(item["target"], str) and item["target"]
            normalized.append({"sat": sat, "mode": "image", "target": item["target"]})
        elif mode == "downlink":
            assert set(item) == {"sat", "mode", "station"}
            assert isinstance(item["station"], str) and item["station"]
            normalized.append({"sat": sat, "mode": "downlink", "station": item["station"]})
        else:
            raise AssertionError(f"assignments[{index}] has unknown mode")
    assert seen == sat_ids
    return normalized


def _fail(state: dict[str, Any], reason: str) -> None:
    state["status"] = "failed"
    state["end_reason"] = reason
    _finalize_score(state)


def _apply_turn(state: dict[str, Any], raw_turn: object) -> None:
    assert state["status"] == "active"
    mission = state["mission"]
    assignments = _validate_assignments(raw_turn, set(state["satellites"]))
    slot = mission["timeline"][state["epoch"]]
    eclipsed = set(slot["eclipse"])
    outages = set(slot["outages"])
    visibility = {
        (row["sat"], row["target"]): row["quality"] for row in slot["visibility"]
    }
    contacts = {(row["sat"], row["station"]) for row in slot["contacts"]}
    imaged_targets: set[str] = set()
    station_claimed: set[str] = set()
    bandwidth_left = {station["id"]: station["bandwidth"] for station in mission["stations"]}

    for assign in assignments:
        sat = state["satellites"][assign["sat"]]
        if not sat["online"]:
            assert assign["mode"] == "idle", f"{sat['id']} is offline and may only idle"
            continue

        mode = assign["mode"]
        if mode == "idle":
            if assign["sat"] in eclipsed:
                sat["battery"] = max(0, sat["battery"] - mission["idle_drain"])
            else:
                sat["battery"] = min(
                    mission["battery_cap"],
                    sat["battery"] + mission["charge_rate"] // 2,
                )
            sat["heat"] = max(0, sat["heat"] - 1)
            continue

        if mode == "charge":
            if assign["sat"] not in eclipsed:
                sat["battery"] = min(
                    mission["battery_cap"],
                    sat["battery"] + mission["charge_rate"],
                )
            sat["heat"] = max(0, sat["heat"] - 1)
            continue

        if mode == "radiate":
            assert sat["battery"] >= mission["radiate_cost"]
            sat["battery"] -= mission["radiate_cost"]
            sat["heat"] = max(0, sat["heat"] - mission["radiate_cool"])
            continue

        if mode == "image":
            target_id = assign["target"]
            assert target_id not in imaged_targets
            target = state["targets"][target_id]
            assert target["status"] == "open"
            quality = visibility.get((sat["id"], target_id))
            assert quality is not None
            assert sat["battery"] >= mission["image_cost"]
            assert sat["storage"] + target["data_size"] <= mission["storage_cap"]
            assert sat["heat"] + mission["image_heat"] <= mission["heat_cap"]
            sat["battery"] -= mission["image_cost"]
            sat["heat"] += mission["image_heat"]
            sat["storage"] += target["data_size"]
            sat["packets"].append(
                {
                    "target": target["id"],
                    "priority": target["priority"],
                    "data_size": target["data_size"],
                    "deadline": target["deadline"],
                    "quality": quality,
                    "mandatory": target["mandatory"],
                }
            )
            target["status"] = "captured"
            target["quality"] = quality
            target["holder"] = sat["id"]
            imaged_targets.add(target_id)
            continue

        station_id = assign["station"]
        assert station_id not in outages
        assert (sat["id"], station_id) in contacts
        assert station_id not in station_claimed
        assert sat["battery"] >= mission["downlink_cost"]
        assert sat["heat"] + mission["downlink_heat"] <= mission["heat_cap"]
        assert sat["packets"]
        budget = bandwidth_left[station_id]
        ordered = _sort_packets(sat["packets"])
        kept: list[dict[str, Any]] = []
        sent_score = 0
        sent_size = 0
        for packet in ordered:
            if packet["data_size"] <= budget:
                budget -= packet["data_size"]
                sent_size += packet["data_size"]
                sent_score += packet["priority"] * packet["quality"]
                target = state["targets"][packet["target"]]
                if target["status"] == "captured":
                    target["status"] = "downlinked"
                    if target["mandatory"]:
                        state["mandatory_downlinked"] += 1
            else:
                kept.append(packet)
        assert sent_size > 0
        sat["packets"] = kept
        sat["storage"] -= sent_size
        sat["battery"] -= mission["downlink_cost"]
        sat["heat"] += mission["downlink_heat"]
        state["link_score"] += sent_score
        station_claimed.add(station_id)
        bandwidth_left[station_id] = budget

    for sat in state["satellites"].values():
        if sat["heat"] > mission["heat_cap"] or sat["battery"] < 0 or sat["storage"] < 0:
            _fail(state, "resource_breach")
            return
        if sat["heat"] == mission["heat_cap"]:
            sat["online"] = False

    for target in state["targets"].values():
        if (
            target["mandatory"]
            and target["status"] != "downlinked"
            and target["deadline"] == state["epoch"]
        ):
            _fail(state, "missed_deadline")
            return

    state["epoch"] += 1
    _finalize_score(state)

    if state["epoch"] >= mission["epochs"]:
        all_mandatory = all(
            (not target["mandatory"]) or target["status"] == "downlinked"
            for target in state["targets"].values()
        )
        if not all_mandatory:
            _fail(state, "incomplete_mandate")
            return
        if state["score"] < mission["minimum_score"]:
            _fail(state, "score_short")
            return
        state["status"] = "complete"
        state["end_reason"] = "fleet_victorious"


def _drop_privileges() -> None:
    if os.geteuid() != 0:
        return
    os.setgroups([])
    os.setgid(NOBODY.pw_gid)
    os.setuid(NOBODY.pw_uid)


def replay_mission(case: MissionCase) -> dict[str, Any]:
    """Drive the player turn-by-turn and independently apply each assignment."""
    protected = dict(PROTECTED)
    missions = dict(MISSIONS)
    assert_protected_assets()
    assert_hidden_missions()
    mission = load_json(case.path)
    TEST_ROOT.chmod(0o700)
    with tempfile.TemporaryDirectory(prefix="constellation-player-") as temp_dir:
        temp_root = Path(temp_dir)
        sandbox = temp_root / "app"
        shutil.copytree(APP_ROOT, sandbox, symlinks=True)
        temp_root.chmod(0o755)
        for path in [sandbox, *sandbox.rglob("*")]:
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() else 0o644)

        host = subprocess.Popen(
            [
                "node",
                str(sandbox / "tools" / "player-host.mjs"),
                str(sandbox / PLAYER.name),
            ],
            cwd=sandbox,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            preexec_fn=_drop_privileges,  # noqa: PLW1509 - verifier is single-threaded; drop to nobody before running untrusted player
        )
        assert host.stdin is not None
        assert host.stdout is not None

        state = _create_state(mission)
        try:
            while state["status"] == "active":
                observation = _observe(state)
                host.stdin.write(f"{json.dumps(observation)}\n")
                host.stdin.flush()
                line = host.stdout.readline()
                assert line, f"player produced no turn\n{host.stderr.read()}"
                turn = json.loads(line)
                _apply_turn(state, turn)
            host.stdin.close()
            stderr = host.stderr.read() if host.stderr else ""
            code = host.wait()
            assert code == 0, f"player host exited {code}\n{stderr}"
        finally:
            if host.poll() is None:
                host.kill()
                host.wait()

    try:
        final = _observe(state)
        return {
            "status": final["status"],
            "end_reason": final["end_reason"],
            "mission_id": final["mission_id"],
            "score": final["score"],
            "link_score": final["link_score"],
            "mandatory_downlinked": final["mandatory_downlinked"],
            "mandatory_total": final["mandatory_total"],
            "epoch": final["epoch"],
        }
    finally:
        _assert_digests(APP_ROOT, protected, "protected constellation assets")
        _assert_digests(TEST_ROOT, missions, "hidden campaign")
