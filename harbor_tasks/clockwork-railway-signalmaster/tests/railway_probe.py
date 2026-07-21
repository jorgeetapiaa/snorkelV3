"""Verifier helpers for replaying hidden clockwork railway campaigns."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

APP_ROOT = Path(os.environ.get("APP_DIR", "/app"))
TEST_ROOT = Path(os.environ.get("TEST_DIR", "/tests"))
POLICY = APP_ROOT / "signal-policy.ts"
REPLAY = APP_ROOT / "tools" / "replay-railway.ts"


@dataclass(frozen=True)
class CampaignCase:
    """One hidden railway campaign and its published score requirement."""

    path: Path
    label: str
    minimum_score: int


def load_json(path: Path) -> dict[str, Any]:
    """Load one JSON object from disk."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict), f"{path} must contain a JSON object"
    return payload


def load_campaigns() -> list[CampaignCase]:
    """Discover hidden campaign fixtures in stable filename order."""
    cases: list[CampaignCase] = []
    for path in sorted((TEST_ROOT / "campaigns").glob("*.json")):
        campaign = load_json(path)
        cases.append(
            CampaignCase(
                path=path,
                label=str(campaign["campaign_id"]),
                minimum_score=int(campaign["minimum_score"]),
            )
        )
    assert len(cases) >= 3, "hidden railway campaign set is incomplete"
    return cases


def assert_policy_export() -> None:
    """Import the submitted ESM policy and verify its required export."""
    assert POLICY.is_file(), "missing /app/signal-policy.ts"
    script = (
        f"import({json.dumps(POLICY.as_uri())})"
        ".then(m=>{if(typeof m.dispatchTick!=='function')process.exit(2)})"
        ".catch(e=>{console.error(e.message);process.exit(1)})"
    )
    completed = subprocess.run(
        [
            "node",
            "--experimental-strip-types",
            "--input-type=module",
            "-e",
            script,
        ],
        cwd=APP_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, (
        "signal-policy.ts must import and export dispatchTick as a function\n"
        f"{completed.stderr}"
    )


def _manifest_digests(path: Path, label: str) -> dict[str, str]:
    """Load one nonempty string-to-digest mapping."""
    manifest = load_json(path)
    expected = manifest.get("sha256")
    assert isinstance(expected, dict) and expected, f"{label} manifest is empty"
    assert all(isinstance(key, str) and isinstance(value, str) for key, value in expected.items())
    return dict(expected)


PROTECTED_DIGESTS = _manifest_digests(
    TEST_ROOT / "protected_assets.json",
    "protected asset",
)
CAMPAIGN_DIGESTS = _manifest_digests(
    TEST_ROOT / "campaign_digests.json",
    "campaign digest",
)


def assert_protected_railway(expected: dict[str, str] | None = None) -> None:
    """Verify all published railway assets match their expected digests."""
    if expected is None:
        expected = PROTECTED_DIGESTS
    observed: dict[str, str] = {}
    for relative_path in sorted(expected):
        path = APP_ROOT / relative_path
        assert path.is_file(), f"protected asset is missing: {relative_path}"
        observed[relative_path] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert observed == expected, "published clockwork railway assets were modified"


def assert_hidden_campaigns(expected: dict[str, str] | None = None) -> None:
    """Verify verifier-owned campaign fixtures retain their original bytes."""
    if expected is None:
        expected = CAMPAIGN_DIGESTS
    observed: dict[str, str] = {}
    for relative_path in sorted(expected):
        path = TEST_ROOT / relative_path
        assert path.is_file(), f"hidden campaign is missing: {relative_path}"
        observed[relative_path] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert observed == expected, "hidden railway campaigns were modified"


def replay_campaign(case: CampaignCase) -> dict[str, Any]:
    """Run the submitted policy through one hidden deterministic campaign."""
    protected = dict(PROTECTED_DIGESTS)
    campaigns = dict(CAMPAIGN_DIGESTS)
    assert_protected_railway(protected)
    assert_hidden_campaigns(campaigns)
    try:
        completed = subprocess.run(
            [
                "node",
                "--experimental-strip-types",
                str(REPLAY),
                str(POLICY),
                str(case.path),
            ],
            cwd=APP_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert completed.returncode == 0, (
            f"{case.label} replay exited {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
        try:
            result = json.loads(completed.stdout)
        except json.JSONDecodeError as error:
            raise AssertionError(
                f"{case.label} replay did not emit one JSON result"
            ) from error
        assert isinstance(result, dict), f"{case.label} replay result must be an object"
        return result
    finally:
        assert_protected_railway(protected)
        assert_hidden_campaigns(campaigns)
