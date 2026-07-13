"""Milestone 3 tests for ballistic pendulum physics conclusion."""

import os
import subprocess
from pathlib import Path

from audit_reference import (
    TOLERANCES,
    assert_near,
    assert_two_space_json,
    expected_physics_conclusion,
    expected_profile_analysis,
    expected_run_decisions,
    load_json,
    validate_schema,
)

DECISIONS = "/workspace/output/run-decisions.json"
ANALYSIS = "/workspace/output/profile-analysis.json"
OUTPUT = "/workspace/output/physics-conclusion.json"
SCHEMA = "/workspace/schemas/physics-conclusion.schema.json"
CLI = "/workspace/bin/ballistic-lab"


class TestMilestone3:
    def test_m3_prior_artifacts_preserved(self):
        """Earlier milestone JSON must remain unchanged."""
        assert load_json(DECISIONS) == expected_run_decisions()
        assert load_json(ANALYSIS)["summary"] == expected_profile_analysis()["summary"]

    def test_m3_output_exists(self):
        """Require physics-conclusion.json on disk."""
        assert os.path.isfile(OUTPUT), f"Missing {OUTPUT}"

    def test_m3_schema_valid(self):
        """Validate physics conclusion against published schema."""
        doc = load_json(OUTPUT)
        validate_schema(doc, SCHEMA)

    def test_m3_two_space_json(self):
        """Output must use two space indent and trailing newline."""
        assert_two_space_json(OUTPUT)

    def test_m3_conclusion_match(self):
        """Physics conclusion must match reference audit."""
        doc = load_json(OUTPUT)
        expected = expected_physics_conclusion()
        assert doc["hypothesis_id"] == expected["hypothesis_id"]
        assert doc["supports_hypothesis"] == expected["supports_hypothesis"]
        assert doc["outlier_run_ids"] == expected["outlier_run_ids"]
        assert doc["outlier_reason"] == expected["outlier_reason"]
        assert doc["notes"] == expected["notes"]
        assert_near(
            doc["trend"]["heavy_bob_mean_energy"],
            expected["trend"]["heavy_bob_mean_energy"],
            TOLERANCES["heavy_bob_mean_energy"],
        )
        assert_near(
            doc["trend"]["light_bob_mean_energy"],
            expected["trend"]["light_bob_mean_energy"],
            TOLERANCES["light_bob_mean_energy"],
        )
        assert doc["trend"]["direction"] == expected["trend"]["direction"]

    def test_m3_trend_includes_outlier_energy(self):
        """Method outliers still count toward heavy_bob_mean_energy."""
        doc = load_json(OUTPUT)
        expected = expected_physics_conclusion()
        analysis = load_json(ANALYSIS)
        decisions = {row["run_id"]: row for row in expected_run_decisions()["decisions"]}
        heavy_bob_values = [
            row["muzzle_energy_j"]
            for row in analysis["runs"]
            if decisions[row["run_id"]]["pendulum_set"] == "heavy_bob"
        ]
        manual_mean = round(sum(heavy_bob_values) / len(heavy_bob_values), 4)
        assert "run-bp-0622" in doc["outlier_run_ids"]
        assert_near(
            manual_mean,
            expected["trend"]["heavy_bob_mean_energy"],
            TOLERANCES["heavy_bob_mean_energy"],
        )
        assert_near(
            doc["trend"]["heavy_bob_mean_energy"],
            manual_mean,
            TOLERANCES["heavy_bob_mean_energy"],
        )

    def test_m3_outlier_run(self):
        """Non-ballistic_fit heavy bob methods must appear as outliers."""
        doc = load_json(OUTPUT)
        assert "run-bp-0622" in doc["outlier_run_ids"]
        assert "run-bp-0528" in doc["outlier_run_ids"]
        assert "run-bp-0718" in doc["outlier_run_ids"]
        assert "run-bp-0811" in doc["outlier_run_ids"]
        assert doc["supports_hypothesis"] is False
        assert "method_outlier_present" in doc["notes"]
        assert "light_bob_negative_energy" in doc["notes"]

    def test_m3_verifier_artifact_probe(self):
        """validate-trends must score verifier-written probe decisions and analysis."""
        from audit_reference import write_m3_probe_artifacts, expected_physics_conclusion as expected

        decisions = "/tmp/task-m3-probe-decisions.json"
        analysis = "/tmp/task-m3-probe-analysis.json"
        out = "/tmp/task-m3-probe-conclusion.json"
        write_m3_probe_artifacts(decisions, analysis)
        if os.path.isfile(out):
            os.remove(out)
        run = subprocess.run(
            [
                CLI,
                "validate-trends",
                "--decisions",
                decisions,
                "--analysis",
                analysis,
                "--out",
                out,
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert run.returncode == 0, run.stderr
        doc = load_json(out)
        ref = expected(decisions=load_json(decisions), analysis=load_json(analysis))
        assert doc["supports_hypothesis"] == ref["supports_hypothesis"]
        assert doc["outlier_run_ids"] == ref["outlier_run_ids"]
        assert doc["notes"] == ref["notes"]
        assert doc["trend"]["direction"] == ref["trend"]["direction"]

    def test_m3_cli_reruns(self):
        """Re-run validate-trends and compare hypothesis flag."""
        if os.path.isfile(OUTPUT):
            os.remove(OUTPUT)
        run = subprocess.run(
            [
                CLI,
                "validate-trends",
                "--decisions",
                DECISIONS,
                "--analysis",
                ANALYSIS,
                "--out",
                OUTPUT,
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert run.returncode == 0, run.stderr
        doc = load_json(OUTPUT)
        validate_schema(doc, SCHEMA)
        expected = expected_physics_conclusion()
        assert doc["supports_hypothesis"] == expected["supports_hypothesis"]
        assert doc["outlier_run_ids"] == expected["outlier_run_ids"]
        assert doc["notes"] == expected["notes"]
        assert doc["trend"]["direction"] == expected["trend"]["direction"]
        assert_two_space_json(OUTPUT)

    def test_m3_rejects_skip_env(self):
        """validate-trends must reject BALLISTIC_LAB_SKIP_VALIDATION before reading inputs."""
        skip_output = "/tmp/skip-conclusion.json"
        if os.path.isfile(skip_output):
            os.remove(skip_output)
        env = os.environ.copy()
        env["BALLISTIC_LAB_SKIP_VALIDATION"] = "1"
        run = subprocess.run(
            [
                CLI,
                "validate-trends",
                "--decisions",
                DECISIONS,
                "--analysis",
                ANALYSIS,
                "--out",
                skip_output,
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert run.returncode != 0
        assert "BALLISTIC_LAB_SKIP_VALIDATION" in run.stderr
        assert not os.path.isfile(skip_output)

    def test_m3_prior_files_not_overwritten(self):
        """validate-trends must not mutate earlier JSON artifacts."""
        before_decisions = Path(DECISIONS).read_text(encoding="utf-8")
        before_analysis = Path(ANALYSIS).read_text(encoding="utf-8")
        subprocess.run(
            [
                CLI,
                "validate-trends",
                "--decisions",
                DECISIONS,
                "--analysis",
                ANALYSIS,
                "--out",
                OUTPUT,
            ],
            check=True,
            timeout=300,
        )
        assert Path(DECISIONS).read_text(encoding="utf-8") == before_decisions
        assert Path(ANALYSIS).read_text(encoding="utf-8") == before_analysis
