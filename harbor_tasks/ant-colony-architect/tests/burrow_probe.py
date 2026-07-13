"""Task-specific replay helpers for the colony policy verifier."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
POLICY_PATH = APP_ROOT / "colony-policy.mjs"
REPLAY_PATH = APP_ROOT / "tools" / "replay-field.mjs"
PROTECTED_DIGESTS_PATH = TEST_ROOT / "protected_digests.json"
REPLAY_PREFIX = "COLONY_REPLAY "


@dataclass(frozen=True)
class CampaignCase:
    """Describe one hidden deterministic campaign and its score floor."""

    label: str
    tier: str
    seed: int
    minimum_score: int


def _normalized_bytes(path: Path) -> bytes:
    text = path.read_text(encoding="utf-8")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    return f"{normalized}\n".encode()


def _digest(path: Path) -> str:
    return hashlib.sha256(_normalized_bytes(path)).hexdigest()


def load_campaigns() -> list[CampaignCase]:
    """Load hidden campaign records and validate their verifier-side shape."""
    raw = json.loads((TEST_ROOT / "hidden_campaigns.json").read_text(encoding="utf-8"))
    assert isinstance(raw, list) and raw, "hidden campaign set must be a nonempty list"
    cases = []
    for entry in raw:
        assert isinstance(entry, dict), "hidden campaign entries must be objects"
        assert entry.get("tier") in {"trail", "river"}, "hidden campaign tier is invalid"
        assert isinstance(entry.get("seed"), int), "hidden campaign seed must be an integer"
        assert isinstance(entry.get("minimum_score"), int), "score floor must be an integer"
        cases.append(
            CampaignCase(
                label=str(entry["label"]),
                tier=str(entry["tier"]),
                seed=int(entry["seed"]),
                minimum_score=int(entry["minimum_score"]),
            )
        )
    return cases


def assert_protected_field() -> None:
    """Confirm every immutable engine and replay file matches its shipped digest."""
    expected = json.loads(PROTECTED_DIGESTS_PATH.read_text(encoding="utf-8"))
    files = expected.get("files")
    assert isinstance(files, dict) and files, "protected digest manifest is empty"
    assert not any(str(value).startswith("REGENERATE") for value in files.values()), (
        "protected digest manifest was not finalized"
    )

    observed_paths = {
        str(path.relative_to(APP_ROOT)).replace("\\", "/"): path
        for root in (APP_ROOT / "colony", APP_ROOT / "tools", APP_ROOT / "campaigns")
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }
    package_path = APP_ROOT / "package.json"
    observed_paths[str(package_path.relative_to(APP_ROOT)).replace("\\", "/")] = package_path

    assert set(observed_paths) == set(files), (
        "protected field inventory changed: "
        f"missing={sorted(set(files) - set(observed_paths))}, "
        f"unexpected={sorted(set(observed_paths) - set(files))}"
    )
    mismatches = [
        relative
        for relative, path in observed_paths.items()
        if not path.exists() or _digest(path) != files[relative]
    ]
    assert not mismatches, f"protected field files changed: {mismatches}"


def assert_policy_export() -> None:
    """Import the submitted module and require the named policy function."""
    assert POLICY_PATH.is_file(), f"missing policy module at {POLICY_PATH}"
    script = (
        "import { pathToFileURL } from 'node:url';"
        f"const m=await import(pathToFileURL({json.dumps(str(POLICY_PATH))}).href);"
        "if(typeof m.selectTurn!=='function')"
        "throw new Error('selectTurn export is not a function');"
    )
    completed = subprocess.run(
        ["node", "--input-type=module", "--eval", script],
        cwd=APP_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, (
        "policy module import failed:\n"
        f"stdout:\n{completed.stdout}\n"
        f"stderr:\n{completed.stderr}"
    )


def replay_campaign(case: CampaignCase) -> dict[str, Any]:
    """Replay one hidden campaign through the in-process policy driver."""
    payload = [{"label": case.label, "tier": case.tier, "seed": case.seed}]
    completed = subprocess.run(
        ["node", str(REPLAY_PATH), str(POLICY_PATH), "-"],
        cwd=APP_ROOT,
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, (
        f"replay driver failed for {case.label}:\n"
        f"stdout:\n{completed.stdout}\n"
        f"stderr:\n{completed.stderr}"
    )
    result_lines = [
        line.removeprefix(REPLAY_PREFIX)
        for line in completed.stdout.splitlines()
        if line.startswith(REPLAY_PREFIX)
    ]
    assert result_lines, f"replay driver produced no result for {case.label}"
    decoded = json.loads(result_lines[-1])
    assert isinstance(decoded, list) and len(decoded) == 1, (
        f"unexpected replay result shape for {case.label}"
    )
    return decoded[0]
