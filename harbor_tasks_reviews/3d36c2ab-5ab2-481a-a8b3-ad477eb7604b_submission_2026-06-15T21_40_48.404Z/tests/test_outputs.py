"""Terminal-Bench harness: pytest delegates to Maven JUnit plus benchmark JSON."""

from __future__ import annotations

import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

APP = Path("/app")
REPORT = APP / "output" / "secret_repl_report.json"
SUMMARY_KEYS = (
    "tombstone_authority_ok",
    "rotation_determinism_ok",
    "failover_resurrection_ok",
    "propagation_order_ok",
)

REQUIRED_JUNIT_METHODS = frozenset(
    {
        "replication_policy_reads_primary_file_not_defaults",
        "tombstone_policy_reads_primary_file_not_defaults",
        "revoked_secret_not_resurrected_after_sync",
        "concurrent_rotations_resolve_lexicographic_rotation_id",
        "failover_does_not_resurrect_revoked_secret",
        "tombstone_propagation_is_transitive_before_rotation_merge",
        "authoritative_tombstone_merge_uses_max_epoch",
        "stale_credential_suppressed_when_written_before_tombstone_epoch",
        "sync_merges_rotations_only_after_tombstone_phase",
        "dependent_child_revoked_when_parent_revoked_before_sync",
        "dependent_link_lookup_uses_registered_paths",
        "transitive_propagation_reaches_four_level_chain",
        "credential_suppressed_at_exact_tombstone_epoch",
        "tombstone_merge_applies_when_quorum_sources_report_revocation",
        "tombstone_merge_suppression_completes_before_rotation_merge",
    }
)


def test_maven_junit_passes() -> None:
    """Runs the copied integration JUnit suite against the agent-edited /app sources."""
    result = subprocess.run(
        ["mvn", "-q", "-DskipTests=false", "test"],
        cwd=APP,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        "mvn test failed\nstdout:\n"
        f"{result.stdout}\nstderr:\n{result.stderr}"
    )


def _integration_surefire_reports() -> list[Path]:
    """Locate Surefire XML reports for SecretReplIntegrationTest."""
    report_dir = APP / "target" / "surefire-reports"
    reports = sorted(report_dir.glob("TEST-*.xml"))
    assert reports, f"no Surefire XML under {report_dir}"
    integration = [p for p in reports if "SecretReplIntegrationTest" in p.name]
    assert integration, "SecretReplIntegrationTest was not executed by Surefire"
    return integration


def test_surefire_ran_integration_suite_with_zero_failures() -> None:
    """Parses Surefire XML so reward cannot rely on a benchmark jar that skips JUnit."""
    for path in _integration_surefire_reports():
        root = ET.parse(path).getroot()
        failures = int(root.attrib.get("failures", "0"))
        errors = int(root.attrib.get("errors", "0"))
        ran = int(root.attrib.get("tests", "0"))
        assert failures == 0 and errors == 0, f"{path.name} has failures or errors"
        assert ran > 0, f"{path.name} did not run any test methods"


def test_surefire_covers_instruction_behaviors_via_junit() -> None:
    """Requires SecretReplIntegrationTest to run every instruction-mapped JUnit method."""
    ran_methods: set[str] = set()
    for path in _integration_surefire_reports():
        root = ET.parse(path).getroot()
        for case in root.iter("testcase"):
            name = case.attrib.get("name", "")
            if name:
                ran_methods.add(name)
    missing = REQUIRED_JUNIT_METHODS - ran_methods
    assert not missing, f"JUnit did not run instruction-mapped tests: {sorted(missing)}"


def test_benchmark_jar_writes_all_summary_flags_true() -> None:
    """Runs the shaded benchmark jar and requires every summary boolean to be true."""
    APP.joinpath("output").mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            "java",
            "-jar",
            str(APP / "target" / "secret-repl-1.0.0.jar"),
            str(REPORT),
        ],
        cwd=APP,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        "benchmark jar failed\nstdout:\n"
        f"{result.stdout}\nstderr:\n{result.stderr}"
    )
    assert REPORT.is_file(), f"missing benchmark report: {REPORT}"
    payload = json.loads(REPORT.read_text(encoding="utf-8"))
    assert list(payload.keys()) == ["summary"], "top-level JSON must only contain summary"
    summary = payload["summary"]
    assert sorted(summary.keys()) == sorted(SUMMARY_KEYS), "unexpected summary keys"
    for key in SUMMARY_KEYS:
        assert summary[key] is True, f"summary.{key} must be true"
