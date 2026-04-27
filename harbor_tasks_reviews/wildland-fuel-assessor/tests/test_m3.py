"""Tests for milestone 3: structure risk map and treatment prescriptions."""
import csv
import json
import math
import subprocess
from pathlib import Path

import pytest


REPORT_JSON = Path("/app/output/assessment_report.json")
STRUCTURES_JSON = Path("/app/data/structures/structures.json")
PLOTS_DIR = Path("/app/data/plots")
FIRE_BEHAVIOR_CSV = Path("/app/output/fire_behavior.csv")
SBT = "/usr/local/sbt/bin/sbt"

EARTH_RADIUS_M = 6_371_000.0
FT_PER_M = 0.3048
FLAME_THRESHOLD_FT = 4.0
THIN = {"TU5", "TL3"}
BURN = {"GR1", "GR2", "SH2", "SH5"}
WORST = "97th_percentile"


def _haversine(lon1, lat1, lon2, lat2):
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return EARTH_RADIUS_M * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _structures():
    return json.loads(STRUCTURES_JSON.read_text())


def _plots():
    return sorted(
        (json.loads(p.read_text()) for p in PLOTS_DIR.glob("*.json")),
        key=lambda d: d["plot_id"],
    )


def _worst_rows():
    with open(FIRE_BEHAVIOR_CSV, newline="") as f:
        rdr = csv.DictReader(f)
        return {row["plot_id"]: row for row in rdr if row["scenario"] == WORST}


def _expected_report():
    plots = _plots()
    worst = _worst_rows()
    entries = []
    for s in _structures():
        max_m = s["defensible_space_ft"] * FT_PER_M
        covered = [
            p for p in plots
            if _haversine(s["longitude"], s["latitude"], p["longitude"], p["latitude"]) <= max_m
        ]
        high = [p for p in covered if float(worst[p["plot_id"]]["flame_length_ft"]) > FLAME_THRESHOLD_FT]
        hr_ids = sorted(p["plot_id"] for p in high)
        at_risk = bool(hr_ids)
        if hr_ids:
            counts = {}
            for p in high:
                fm = worst[p["plot_id"]]["fuel_model"]
                counts[fm] = counts.get(fm, 0) + 1
            mx = max(counts.values())
            dominant = sorted(k for k, v in counts.items() if v == mx)[0]
        else:
            dominant = ""
        if not at_risk:
            prescription = ""
        elif dominant in THIN:
            prescription = "mechanical_thinning"
        elif dominant in BURN:
            prescription = "prescribed_burn"
        else:
            prescription = "mixed"
        entries.append(dict(
            structure_id=s["structure_id"],
            at_risk=at_risk,
            high_risk_plot_ids=hr_ids,
            dominant_fuel_model=dominant,
            prescription=prescription,
        ))
    return entries


@pytest.fixture(scope="module", autouse=True)
def _invoke_report():
    """remove m3 output and exercise the report subcommand of the FuelAssessorApp CLI"""
    REPORT_JSON.unlink(missing_ok=True)
    result = subprocess.run(
        [SBT, "--batch", "run report"],
        cwd="/app",
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0:
        pytest.fail(
            f"FuelAssessorApp 'report' subcommand failed (exit {result.returncode}). "
            f"stdout tail: {result.stdout[-400:]} stderr tail: {result.stderr[-400:]}"
        )


class TestMilestone3:
    """structure risk mapping and treatment prescription generation"""

    def test_report_file_exists_and_parses(self):
        """assessment_report.json produced by the report subcommand parses as a JSON object"""
        assert REPORT_JSON.exists(), f"{REPORT_JSON} does not exist"
        doc = json.loads(REPORT_JSON.read_text())
        assert isinstance(doc, dict), "top-level JSON must be an object"
        assert "structures" in doc and "summary" in doc, "missing required top-level keys"

    def test_structure_entries_present_in_source_order(self):
        """structures array matches the source structures.json order"""
        doc = json.loads(REPORT_JSON.read_text())
        expected_ids = [s["structure_id"] for s in _structures()]
        actual_ids = [e["structure_id"] for e in doc["structures"]]
        assert actual_ids == expected_ids, "structure entries out of order or missing"

    def test_structure_entries_have_required_fields(self):
        """each structure entry has structure_id, at_risk, high_risk_plot_ids, dominant_fuel_model, prescription"""
        doc = json.loads(REPORT_JSON.read_text())
        required = {"structure_id", "at_risk", "high_risk_plot_ids", "dominant_fuel_model", "prescription"}
        for e in doc["structures"]:
            missing = required - set(e.keys())
            assert not missing, f"{e.get('structure_id')} missing fields {sorted(missing)}"
            assert isinstance(e["at_risk"], bool), "at_risk must be boolean"
            assert isinstance(e["high_risk_plot_ids"], list), "high_risk_plot_ids must be list"
            assert isinstance(e["dominant_fuel_model"], str), "dominant_fuel_model must be string"
            assert isinstance(e["prescription"], str), "prescription must be string"

    def test_high_risk_plot_ids_sorted_ascending(self):
        """each structure's high_risk_plot_ids are listed in ascending order"""
        doc = json.loads(REPORT_JSON.read_text())
        for e in doc["structures"]:
            ids = e["high_risk_plot_ids"]
            assert ids == sorted(ids), f"{e['structure_id']}: high_risk_plot_ids not sorted"

    def test_at_risk_assignments_match_rules(self):
        """at_risk, high_risk_plot_ids, dominant_fuel_model, and prescription match the documented rules"""
        doc = json.loads(REPORT_JSON.read_text())
        expected = {e["structure_id"]: e for e in _expected_report()}
        for entry in doc["structures"]:
            sid = entry["structure_id"]
            exp = expected[sid]
            assert entry["at_risk"] == exp["at_risk"], f"{sid}: at_risk mismatch"
            assert entry["high_risk_plot_ids"] == exp["high_risk_plot_ids"], (
                f"{sid}: high_risk_plot_ids differ"
            )
            assert entry["dominant_fuel_model"] == exp["dominant_fuel_model"], (
                f"{sid}: dominant_fuel_model differ"
            )
            assert entry["prescription"] == exp["prescription"], f"{sid}: prescription differ"

    def test_summary_counts_are_consistent(self):
        """summary totals are consistent with the structures array"""
        doc = json.loads(REPORT_JSON.read_text())
        s = doc["summary"]
        entries = doc["structures"]
        assert int(s["total_structures"]) == len(entries), "total_structures mismatch"
        assert int(s["at_risk_count"]) == sum(1 for e in entries if e["at_risk"]), "at_risk_count mismatch"
        assert int(s["total_high_risk_plots"]) == sum(len(e["high_risk_plot_ids"]) for e in entries), (
            "total_high_risk_plots mismatch"
        )
