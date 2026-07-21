"""Independent verifier replay for hidden mycelium frontier campaigns."""

from __future__ import annotations

import hashlib
import json
import os
import pwd
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
PLAYER = APP_ROOT / "frontier-player.mjs"
NOBODY = pwd.getpwnam("nobody")


@dataclass(frozen=True)
class CampaignCase:
    """One hidden frontier campaign and its score floor."""

    path: Path
    label: str
    minimum_score: int
    roots_required: int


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
CAMPAIGNS = _manifest(TEST_ROOT / "campaign_digests.json")


def _assert_digests(root: Path, expected: dict[str, str], label: str) -> None:
    observed = {
        relative: hashlib.sha256((root / relative).read_bytes()).hexdigest()
        for relative in expected
    }
    assert observed == expected, f"{label} files were modified"


def assert_protected_frontier() -> None:
    """Verify all public game files and their inventory."""
    _assert_digests(APP_ROOT, PROTECTED, "protected frontier")
    roots = ["frontier", "tools", "schemas", "field-guide", "campaigns", "examples"]
    observed = {
        str(path.relative_to(APP_ROOT)): (
            "symlink" if path.is_symlink() else "directory" if path.is_dir() else "file"
        )
        for root in roots
        for path in (APP_ROOT / root).rglob("*")
    }
    expected = {path: "file" for path in set(PROTECTED) - {"package.json"}}
    assert observed == expected, "protected frontier inventory changed"


def assert_hidden_campaigns() -> None:
    """Verify hidden campaign bytes remain unchanged."""
    _assert_digests(TEST_ROOT, CAMPAIGNS, "hidden campaign")


def load_campaigns() -> list[CampaignCase]:
    """Load hidden campaigns in deterministic order."""
    cases = []
    for path in sorted((TEST_ROOT / "campaigns").glob("*.json")):
        campaign = load_json(path)
        cases.append(
            CampaignCase(
                path,
                str(campaign["campaign_id"]),
                int(campaign["minimum_score"]),
                len(campaign["required_roots"]),
            )
        )
    assert len(cases) >= 3
    return cases


def assert_player_exists() -> None:
    """Verify the required player program exists."""
    assert PLAYER.is_file(), "missing /app/frontier-player.mjs"


def _closed(value: object, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise AssertionError(f"{label} must contain exactly {sorted(keys)}")
    return value


def _adjacent(campaign: dict[str, Any], left: str, right: str) -> bool:
    return any(set(edge) == {left, right} for edge in campaign["edges"])


def _connected(campaign: dict[str, Any], colonies: dict[str, dict[str, int]]) -> set[str]:
    start = campaign["start"]["patch"]
    if start not in colonies:
        return set()
    reached = {start}
    queue = [start]
    while queue:
        current = queue.pop(0)
        for edge in campaign["edges"]:
            if current not in edge:
                continue
            other = edge[1] if edge[0] == current else edge[0]
            if other in colonies and other not in reached:
                reached.add(other)
                queue.append(other)
    return reached


def _apply_operation(
    campaign: dict[str, Any],
    state: dict[str, Any],
    raw: object,
    index: int,
) -> None:
    assert isinstance(raw, dict), f"operations[{index}] must be an object"
    patches = {patch["id"]: patch for patch in campaign["patches"]}
    if raw.get("type") == "grow":
        operation = _closed(raw, {"type", "from", "to"}, f"operations[{index}]")
        source = state["colonies"].get(operation["from"])
        target = patches.get(operation["to"])
        assert source and target and operation["to"] not in state["colonies"]
        assert _adjacent(campaign, operation["from"], operation["to"])
        assert source["biomass"] > target["hardness"], "growth lacks biomass"
        source["biomass"] -= target["hardness"]
        state["colonies"][operation["to"]] = {"biomass": 1, "resilience": 0}
        return
    operation = _closed(raw, {"type", "patch", "amount"}, f"operations[{index}]")
    assert operation["type"] in {"reinforce", "fruit"}
    assert (
        isinstance(operation["amount"], int)
        and not isinstance(operation["amount"], bool)
        and 1 <= operation["amount"] <= 3
    )
    colony = state["colonies"].get(operation["patch"])
    assert colony and colony["biomass"] > operation["amount"]
    colony["biomass"] -= operation["amount"]
    if operation["type"] == "reinforce":
        colony["resilience"] += operation["amount"]
    else:
        state["fruit_score"] += (
            operation["amount"] * patches[operation["patch"]]["fruit_value"]
        )


def _apply_turn(
    campaign: dict[str, Any],
    state: dict[str, Any],
    raw: object,
) -> None:
    turn = _closed(raw, {"turn", "operations"}, "turn plan")
    assert type(turn["turn"]) is int, "turn must be an integer"
    assert turn["turn"] == state["turn"]
    assert isinstance(turn["operations"], list)
    assert len(turn["operations"]) <= campaign["operation_limit"]
    for index, operation in enumerate(turn["operations"]):
        _apply_operation(campaign, state, operation, index)
    event = campaign["events"][state["turn"]]
    patches = {patch["id"]: patch for patch in campaign["patches"]}
    for patch_id, colony in state["colonies"].items():
        patch = patches[patch_id]
        colony["biomass"] = min(
            campaign["biomass_cap"],
            colony["biomass"] + patch["nutrient"] + event["rain"],
        )
        hazard = event["frost"] + (3 if patch_id in event["blight"] else 0)
        absorbed = min(colony["resilience"], hazard)
        colony["resilience"] -= absorbed
        colony["biomass"] -= hazard - absorbed
    state["colonies"] = {
        patch_id: colony
        for patch_id, colony in state["colonies"].items()
        if colony["biomass"] > 0
    }
    retained = _connected(campaign, state["colonies"])
    state["colonies"] = {
        patch_id: colony
        for patch_id, colony in state["colonies"].items()
        if patch_id in retained
    }
    assert campaign["start"]["patch"] in state["colonies"], "heartwood was lost"
    state["turn"] += 1


def _score(state: dict[str, Any]) -> int:
    return state["fruit_score"] + sum(
        25 + colony["biomass"] * 5 + colony["resilience"] * 8
        for colony in state["colonies"].values()
    )


def _drop_privileges() -> None:
    os.setgroups([])
    os.setgid(NOBODY.pw_gid)
    os.setuid(NOBODY.pw_uid)


def replay_campaign(case: CampaignCase) -> dict[str, Any]:
    """Run a player once and independently replay its complete season plan."""
    protected = dict(PROTECTED)
    campaigns = dict(CAMPAIGNS)
    assert_protected_frontier()
    assert_hidden_campaigns()
    campaign = load_json(case.path)
    TEST_ROOT.chmod(0o700)
    with tempfile.TemporaryDirectory(prefix="frontier-player-") as temp_dir:
        temp_root = Path(temp_dir)
        sandbox = temp_root / "app"
        shutil.copytree(APP_ROOT, sandbox, symlinks=True)
        temp_root.chmod(0o755)
        for path in [sandbox, *sandbox.rglob("*")]:
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() else 0o644)
        completed = subprocess.run(
            [
                "node",
                str(sandbox / "tools" / "player-host.mjs"),
                str(sandbox / PLAYER.name),
            ],
            cwd=sandbox,
            input=json.dumps(campaign),
            capture_output=True,
            text=True,
            check=False,
            preexec_fn=_drop_privileges,
        )
    try:
        assert completed.returncode == 0, (
            f"player exited {completed.returncode}\n{completed.stderr}"
        )
        plan = json.loads(completed.stdout)
        plan = _closed(plan, {"campaign_id", "turns"}, "plan")
        assert plan["campaign_id"] == campaign["campaign_id"]
        assert isinstance(plan["turns"], list)
        assert len(plan["turns"]) == campaign["turns"]
        state: dict[str, Any] = {
            "turn": 0,
            "colonies": {
                campaign["start"]["patch"]: {
                    "biomass": campaign["start"]["biomass"],
                    "resilience": 0,
                }
            },
            "fruit_score": 0,
        }
        for turn in plan["turns"]:
            _apply_turn(campaign, state, turn)
        roots = sum(root in state["colonies"] for root in campaign["required_roots"])
        score = _score(state)
        return {
            "status": "complete",
            "end_reason": (
                "frontier_fruited"
                if roots == len(campaign["required_roots"])
                and score >= campaign["minimum_score"]
                else "frontier_withered"
            ),
            "campaign_id": campaign["campaign_id"],
            "turns": state["turn"],
            "patches_held": len(state["colonies"]),
            "roots_held": roots,
            "roots_required": len(campaign["required_roots"]),
            "fruit_score": state["fruit_score"],
            "score": score,
        }
    finally:
        _assert_digests(APP_ROOT, protected, "protected frontier")
        _assert_digests(TEST_ROOT, campaigns, "hidden campaign")
