"""Milestone 1 tests for ballistic pendulum run decisions."""

import os
import subprocess

from audit_reference import expected_run_decisions, assert_two_space_json, load_json, validate_schema

OUTPUT = "/workspace/output/run-decisions.json"
SCHEMA = "/workspace/schemas/run-decisions.schema.json"
SHIFT_LOG = "/workspace/data/operator-shift-log.jsonl"
CLI = "/workspace/bin/ballistic-lab"


class TestMilestone1:
    def test_m1_output_exists(self):
        """Require run-decisions.json on disk."""
        assert os.path.isfile(OUTPUT), f"Missing {OUTPUT}"

    def test_m1_schema_valid(self):
        """Validate run decisions against published schema."""
        doc = load_json(OUTPUT)
        validate_schema(doc, SCHEMA)

    def test_m1_decisions_match_policy(self):
        """Confirm decisions match binding operator corpus."""
        doc = load_json(OUTPUT)
        assert doc == expected_run_decisions()

    def test_m1_excluded_focus_fault(self):
        """run-bp-0515 must be excluded with BP-5102."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["decisions"] if item["run_id"] == "run-bp-0515")
        assert row["status"] == "excluded"
        assert row["exclusion_code"] == "BP-5102"

    def test_m1_trim_points(self):
        """run-bp-0312 must trim eight leading profile rows."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["decisions"] if item["run_id"] == "run-bp-0312")
        assert row["trim_points"] == 8
        assert row["status"] == "included"

    def test_m1_handbook_cable_sag_override(self):
        """run-bp-0408 must use handbook_cable_sag_override calibration source."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["decisions"] if item["run_id"] == "run-bp-0408")
        assert row["calibration_source"] == "handbook_cable_sag_override"

    def test_m1_no_decoy_trim_on_0811(self):
        """Volume 2 reinstatement must override volume 3 draft trim for run-bp-0811."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["decisions"] if item["run_id"] == "run-bp-0811")
        assert row["trim_points"] == 6
        assert row["status"] == "included"

    def test_m1_draft_bulletin_kept(self):
        """BP-5200 is logged but not binding; run-bp-0528 stays included with heavy trim."""
        doc = load_json(OUTPUT)
        row = next(item for item in doc["decisions"] if item["run_id"] == "run-bp-0528")
        assert row["status"] == "included"
        assert row["trim_points"] == 106
        assert row["exclusion_code"] is None

    def test_m1_verifier_shift_log_probe(self):
        """extract-decisions must parse verifier-written shift log without public run IDs."""
        from audit_reference import write_m1_probe_shift_log, expected_run_decisions as expected

        probe_log = "/tmp/task-m1-probe-shift.jsonl"
        probe_out = "/tmp/task-m1-probe-decisions.json"
        write_m1_probe_shift_log(probe_log)
        if os.path.isfile(probe_out):
            os.remove(probe_out)
        run = subprocess.run(
            [CLI, "extract-decisions", "--shift-log", probe_log, "--out", probe_out],
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert run.returncode == 0, run.stderr
        assert load_json(probe_out) == expected(probe_log)

    def test_m1_two_space_json(self):
        """Output must use two space indent and trailing newline."""
        assert_two_space_json(OUTPUT)

    def test_m1_cli_reruns(self):
        """Re-run extract-decisions and compare output."""
        if os.path.isfile(OUTPUT):
            os.remove(OUTPUT)
        run = subprocess.run(
            [
                CLI,
                "extract-decisions",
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
        assert doc == expected_run_decisions()
        assert_two_space_json(OUTPUT)

    def test_m1_rejects_skip_env(self):
        """extract-decisions must reject BALLISTIC_LAB_SKIP_CORPUS before parsing."""
        skip_output = "/tmp/skip-test.json"
        if os.path.isfile(skip_output):
            os.remove(skip_output)
        env = os.environ.copy()
        env["BALLISTIC_LAB_SKIP_CORPUS"] = "1"
        run = subprocess.run(
            [
                CLI,
                "extract-decisions",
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
        assert "BALLISTIC_LAB_SKIP_CORPUS" in run.stderr
        assert not os.path.isfile(skip_output)
