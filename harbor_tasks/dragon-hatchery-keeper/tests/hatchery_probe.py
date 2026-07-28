"""Verifier helpers for replaying hidden dragon hatchery campaigns."""

from __future__ import annotations

import hashlib
import json
import os
import pwd
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
POLICY = APP_ROOT / "hatchery-policy.mjs"
REPLAY = APP_ROOT / "tools" / "replay-hatchery.mjs"
MANIFEST = TEST_ROOT / "protected_digests.json"

# Submitted policy code is executed under this unprivileged account so it cannot
# read the hidden campaigns, the verifier source, or modify protected state.
KEEPER_USER = os.environ.get("KEEPER_USER", "keeper")
KEEPER_ENV = {
    "PATH": "/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin",
    "HOME": "/tmp",
    "NODE_ENV": "production",
}


def _keeper_ids() -> tuple[int, int]:
    """Resolve the unprivileged replay account's uid and gid."""
    entry = pwd.getpwnam(KEEPER_USER)
    return entry.pw_uid, entry.pw_gid


def _demote(uid: int, gid: int) -> Callable[[], None]:
    """Build a preexec hook that drops the child process to the replay account."""

    def preexec() -> None:
        os.setgid(gid)
        os.setgroups([gid])
        os.setuid(uid)

    return preexec


def run_as_keeper(
    args: list[str], *, check: bool = False, **kwargs: Any
) -> subprocess.CompletedProcess[str]:
    """Run a command as the unprivileged replay account with a scrubbed environment."""
    uid, gid = _keeper_ids()
    return subprocess.run(
        args,
        preexec_fn=_demote(uid, gid),
        env=KEEPER_ENV,
        check=check,
        **kwargs,
    )


def keeper_can_read(path: Path) -> bool:
    """Report whether the replay account can read the given path."""
    return run_as_keeper(["test", "-r", str(path)], check=False).returncode == 0


def keeper_can_write(path: Path) -> bool:
    """Report whether the replay account can write the given path."""
    return run_as_keeper(["test", "-w", str(path)], check=False).returncode == 0


def load_json(path: Path) -> Any:
    """Load one JSON document from disk."""
    return json.loads(path.read_text(encoding="utf-8"))


def assert_protected_assets() -> None:
    """Verify that the published hatchery game assets remain unchanged."""
    manifest = load_json(MANIFEST)
    expected = manifest.get("sha256")
    assert isinstance(expected, dict) and expected
    observed: dict[str, str] = {}
    for relative_path in sorted(expected):
        path = APP_ROOT / relative_path
        assert path.is_file(), f"protected asset is missing: {relative_path}"
        observed[relative_path] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert observed == expected, "published hatchery assets were modified"


def replay_hidden_campaign(campaign: dict[str, Any]) -> dict[str, Any]:
    """Run the submitted keeper policy against one hidden campaign."""
    assert POLICY.is_file(), "missing /app/hatchery-policy.mjs"
    completed = run_as_keeper(
        ["node", str(REPLAY), str(POLICY), "-"],
        cwd=APP_ROOT,
        input=json.dumps(campaign),
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, (
        f"replay exited {completed.returncode}\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise AssertionError(f"replay output is not valid JSON: {error}") from error
    assert isinstance(result, dict), "replay output must be a JSON object"
    return result
