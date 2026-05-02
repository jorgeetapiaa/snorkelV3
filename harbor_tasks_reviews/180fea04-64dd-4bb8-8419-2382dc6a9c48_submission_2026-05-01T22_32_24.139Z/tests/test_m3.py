"""tests for milestone 3: deficiency report generation."""
import json
from pathlib import Path


REPORT_PATH = "/app/hydronet/output/report.json"
RESULTS_PATH = "/app/hydronet/output/results.json"
NETWORK_PATH = "/app/hydronet/data/network.json"


def load_report():
    return json.loads(Path(REPORT_PATH).read_text())


def load_results():
    return json.loads(Path(RESULTS_PATH).read_text())


def load_network():
    return json.loads(Path(NETWORK_PATH).read_text())


class TestMilestone3:
    """tests for milestone 3: deficiency report."""

    def test_report_file_structure(self):
        """verify report.json exists with required keys."""
        assert Path(REPORT_PATH).exists(), f"{REPORT_PATH} not found"
        report = load_report()
        assert "deficient_junctions" in report, "missing 'deficient_junctions' key"
        assert "high_velocity_pipes" in report, "missing 'high_velocity_pipes' key"
        assert "recommendations" in report, "missing 'recommendations' key"

    def test_deficient_junctions_identified(self):
        """verify deficient junctions are flagged with id and pressure_m matching solver."""
        report = load_report()
        results = load_results()

        deficient_entries = report["deficient_junctions"]
        actual_deficient = {j["id"] for j in deficient_entries}
        expected_pressure = {
            j["id"]: j["pressure_m"] for j in results["junctions"] if j["pressure_m"] < 20.0
        }

        assert actual_deficient == set(expected_pressure), (
            f"deficient mismatch: expected={set(expected_pressure)}, actual={actual_deficient}"
        )
        assert len(actual_deficient) >= 2, (
            f"expected at least 2 deficient junctions, got {len(actual_deficient)}"
        )

        for entry in deficient_entries:
            assert "pressure_m" in entry, (
                f"deficient_junctions entry {entry} missing 'pressure_m' field"
            )
            assert isinstance(entry["pressure_m"], (int, float)), (
                f"pressure_m in {entry} must be numeric"
            )
            expected_p = expected_pressure[entry["id"]]
            assert abs(entry["pressure_m"] - expected_p) < 1e-6, (
                f"{entry['id']} pressure_m {entry['pressure_m']} "
                f"does not match solver output {expected_p}"
            )

    def test_high_velocity_pipes_flagged(self):
        """verify pipes with velocity above 3.0 m/s are flagged with id and velocity_ms."""
        report = load_report()
        results = load_results()

        hv_entries = report["high_velocity_pipes"]
        actual_hv = {p["id"] for p in hv_entries}
        expected_velocity = {
            p["id"]: p["velocity_ms"] for p in results["pipes"] if p["velocity_ms"] > 3.0
        }

        assert actual_hv == set(expected_velocity), (
            f"high velocity mismatch: expected={set(expected_velocity)}, actual={actual_hv}"
        )
        assert "P1" in actual_hv, "P1 should be flagged as high velocity"

        for entry in hv_entries:
            assert "velocity_ms" in entry, (
                f"high_velocity_pipes entry {entry} missing 'velocity_ms' field"
            )
            assert isinstance(entry["velocity_ms"], (int, float)), (
                f"velocity_ms in {entry} must be numeric"
            )
            expected_v = expected_velocity[entry["id"]]
            assert abs(entry["velocity_ms"] - expected_v) < 1e-6, (
                f"{entry['id']} velocity_ms {entry['velocity_ms']} "
                f"does not match solver output {expected_v}"
            )

    def test_diameter_upgrade_recommendations(self):
        """verify each deficient junction gets a diameter_upgrade on correct pipe."""
        report = load_report()
        network = load_network()

        upgrades = [
            r for r in report["recommendations"] if r["type"] == "diameter_upgrade"
        ]
        upgrade_map = {r["junction"]: r["pipe"] for r in upgrades}

        deficient_ids = {j["id"] for j in report["deficient_junctions"]}
        assert set(upgrade_map.keys()) == deficient_ids, (
            f"upgrade junctions {set(upgrade_map.keys())} != deficient {deficient_ids}"
        )

        for jid, recommended_pipe in upgrade_map.items():
            incoming = [
                p for p in network["pipes"] if p["to_node"] == jid
            ]
            assert len(incoming) > 0, f"no incoming pipes for {jid}"
            min_dia = min(p["diameter"] for p in incoming)
            smallest_pipes = {p["id"] for p in incoming if p["diameter"] == min_dia}
            assert recommended_pipe in smallest_pipes, (
                f"for {jid}: recommended {recommended_pipe} but smallest-diameter "
                f"incoming pipes are {smallest_pipes}"
            )

    def test_booster_pump_for_severe_deficit(self):
        """verify booster_pump recommended when pressure deficit exceeds 15 m."""
        report = load_report()

        boosters = [
            r for r in report["recommendations"] if r["type"] == "booster_pump"
        ]
        booster_junctions = {r["junction"] for r in boosters}

        deficient = {j["id"]: j["pressure_m"] for j in report["deficient_junctions"]}
        for jid, pressure in deficient.items():
            deficit = 20.0 - pressure
            if deficit > 15.0:
                assert jid in booster_junctions, (
                    f"{jid} has deficit={deficit:.1f}m (>15m) but no booster_pump"
                )
            else:
                assert jid not in booster_junctions, (
                    f"{jid} has deficit={deficit:.1f}m (<=15m) but got booster_pump"
                )
