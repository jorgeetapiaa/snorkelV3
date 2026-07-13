"""Milestone 2 tests for ballistic pendulum profile analysis."""

import os
import subprocess
from pathlib import Path

from audit_reference import (
    TOLERANCES,
    assert_near,
    assert_two_space_json,
    expected_profile_analysis,
    expected_run_decisions,
    load_json,
    validate_schema,
)

DECISIONS = "/workspace/output/run-decisions.json"
OUTPUT = "/workspace/output/profile-analysis.json"
SCHEMA = "/workspace/schemas/profile-analysis.schema.json"
SHIFT_LOG = "/workspace/data/operator-shift-log.jsonl"
CLI = "/workspace/bin/ballistic-lab"


class TestMilestone2:
    def test_m2_prior_decisions_preserved(self):
        """Milestone 1 artifact must remain byte exact."""
        actual = load_json(DECISIONS)
        expected = expected_run_decisions()
        assert actual == expected

    def test_m2_output_exists(self):
        """Require profile-analysis.json on disk."""
        assert os.path.isfile(OUTPUT), f"Missing {OUTPUT}"

    def test_m2_schema_valid(self):
        """Validate profile analysis against published schema."""
        doc = load_json(OUTPUT)
        validate_schema(doc, SCHEMA)

    def test_m2_summary_counts(self):
        """Summary counts must match reference audit."""
        doc = load_json(OUTPUT)
        expected = expected_profile_analysis()
        assert doc["summary"] == expected["summary"]

    def test_m2_run_metrics(self):
        """Each included run must match reference metrics within tolerance."""
        doc = load_json(OUTPUT)
        expected = {row["run_id"]: row for row in expected_profile_analysis()["runs"]}
        for row in doc["runs"]:
            ref = expected[row["run_id"]]
            assert row["method_id"] == ref["method_id"]
            assert row["plateau_points"] == ref["plateau_points"]
            assert_near(
                row["peak_angle_rad"],
                ref["peak_angle_rad"],
                TOLERANCES["peak_angle_rad"],
            )
            assert_near(
                row["muzzle_energy_j"],
                ref["muzzle_energy_j"],
                TOLERANCES["muzzle_energy_j"],
            )
            assert_near(row["snr_rad"], ref["snr_rad"], TOLERANCES["snr_rad"])

    def test_m2_two_space_json(self):
        """Output must use two space indent and trailing newline."""
        assert_two_space_json(OUTPUT)

    def test_m2_trim_before_snr_on_0312(self):
        """run-bp-0312 snr_rad must use post-trim profile rows."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["runs"] if item["run_id"] == "run-bp-0312")
        ref = next(
            item for item in expected_profile_analysis()["runs"] if item["run_id"] == "run-bp-0312"
        )
        assert row["method_id"] == "ballistic_fit"
        assert_near(row["snr_rad"], ref["snr_rad"], TOLERANCES["snr_rad"])

    def test_m2_handbook_method(self):
        """run-bp-0408 must use handbook_cable_sag_override method."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["runs"] if item["run_id"] == "run-bp-0408")
        assert row["method_id"] == "handbook_cable_sag_override"

    def test_m2_edge_regression_fallback(self):
        """run-bp-0622 must fall back to edge_peak."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["runs"] if item["run_id"] == "run-bp-0622")
        assert row["method_id"] == "edge_peak"

    def test_m2_short_tail_low_snr(self):
        """Heavy trim on run-bp-0528 must leave fewer than fifteen rows and select edge_peak."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["runs"] if item["run_id"] == "run-bp-0528")
        assert row["method_id"] == "edge_peak"
        assert row["plateau_points"] < 15

    def test_m2_unstable_plateau_transient(self):
        """Unstable post-trim plateau on run-bp-0718 must select swing_only."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["runs"] if item["run_id"] == "run-bp-0718")
        assert row["method_id"] == "swing_only"

    def test_m2_edge_peak_uses_max_theta(self):
        """edge_peak equilibrium must use max post-trim theta, not the tail median."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["runs"] if item["run_id"] == "run-bp-0622")
        ref = next(
            item for item in expected_profile_analysis()["runs"] if item["run_id"] == "run-bp-0622"
        )
        assert row["method_id"] == "edge_peak"
        assert_near(
            row["peak_angle_rad"],
            ref["peak_angle_rad"],
            TOLERANCES["peak_angle_rad"],
        )

    def test_m2_temp_extrapolation(self):
        """Pressures outside the air density table must extrapolate for run-bp-0820 and run-bp-0825."""
        doc = load_json(OUTPUT)
        expected = {row["run_id"]: row for row in expected_profile_analysis()["runs"]}
        for run_id in ("run-bp-0820", "run-bp-0825"):
            row = next(item for item in doc["runs"] if item["run_id"] == run_id)
            assert_near(
                row["muzzle_energy_j"],
                expected[run_id]["muzzle_energy_j"],
                TOLERANCES["muzzle_energy_j"],
            )

    def test_m2_verifier_pulse_probe(self):
        """analyze-profiles must handle verifier-written low-SNR probe inputs."""
        from audit_reference import write_m2_probe_inputs

        decisions = "/tmp/task-m2-probe-decisions.json"
        shift_log = "/tmp/task-m2-probe-shift.jsonl"
        profile = "/tmp/task-m2-probe-profile.csv"
        out = "/tmp/task-m2-probe-analysis.json"
        write_m2_probe_inputs(decisions, shift_log, profile)
        if os.path.isfile(out):
            os.remove(out)
        run = subprocess.run(
            [
                CLI,
                "analyze-profiles",
                "--decisions",
                decisions,
                "--shift-log",
                shift_log,
                "--out",
                out,
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert run.returncode == 0, run.stderr
        expected = expected_profile_analysis(shift_log, load_json(decisions))
        doc = load_json(out)
        assert doc["summary"] == expected["summary"]
        assert doc["runs"][0]["method_id"] == "edge_peak"

    def test_m2_cli_reruns(self):
        """Re-run analyze-profiles and compare summary."""
        if os.path.isfile(OUTPUT):
            os.remove(OUTPUT)
        run = subprocess.run(
            [
                CLI,
                "analyze-profiles",
                "--decisions",
                DECISIONS,
                "--shift-log",
                SHIFT_LOG,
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
        expected = expected_profile_analysis()
        assert doc["summary"] == expected["summary"]
        rerun_row = next(item for item in doc["runs"] if item["run_id"] == "run-bp-0622")
        ref_row = next(item for item in expected["runs"] if item["run_id"] == "run-bp-0622")
        assert rerun_row["method_id"] == ref_row["method_id"]
        assert_near(
            rerun_row["muzzle_energy_j"],
            ref_row["muzzle_energy_j"],
            TOLERANCES["muzzle_energy_j"],
        )
        assert_two_space_json(OUTPUT)

    def test_m2_rejects_skip_env(self):
        """analyze-profiles must reject BALLISTIC_LAB_SKIP_ANALYSIS before reading profiles."""
        skip_output = "/tmp/skip-analysis.json"
        if os.path.isfile(skip_output):
            os.remove(skip_output)
        env = os.environ.copy()
        env["BALLISTIC_LAB_SKIP_ANALYSIS"] = "1"
        run = subprocess.run(
            [
                CLI,
                "analyze-profiles",
                "--decisions",
                DECISIONS,
                "--shift-log",
                SHIFT_LOG,
                "--out",
                skip_output,
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert run.returncode != 0
        assert "BALLISTIC_LAB_SKIP_ANALYSIS" in run.stderr
        assert not os.path.isfile(skip_output)

    def test_m2_decisions_not_overwritten(self):
        """Running analyze-profiles must not mutate run-decisions.json."""
        before = Path(DECISIONS).read_text(encoding="utf-8")
        subprocess.run(
            [
                CLI,
                "analyze-profiles",
                "--decisions",
                DECISIONS,
                "--shift-log",
                SHIFT_LOG,
                "--out",
                OUTPUT,
            ],
            check=True,
            timeout=300,
        )
        after = Path(DECISIONS).read_text(encoding="utf-8")
        assert before == after
