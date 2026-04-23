"""Milestone 3: report generation with rankings, alerts, recommendations."""
import json
import subprocess
from pathlib import Path

BINARY = "/app/bin/splice-tracker"


def _store_and_report(belt_id, db_path):
    """Store data, then run report for the given belt."""
    subprocess.run(
        [
            BINARY, "store",
            "--db", db_path,
            "--belt-config", f"/app/data/belts/{belt_id}.json",
            "--splices", f"/app/data/splices/{belt_id}_splices.csv",
            "--tension", f"/app/data/tension/{belt_id}_tension.csv",
            "--temperature", f"/app/data/temperature/{belt_id}_temp.csv",
        ],
        check=True,
        capture_output=True,
    )
    out_path = f"/tmp/report_{belt_id}.json"
    subprocess.run(
        [
            BINARY, "report",
            "--db", db_path,
            "--belt", belt_id,
            "--output", out_path,
        ],
        check=True,
        capture_output=True,
    )
    return json.loads(Path(out_path).read_text())


class TestMilestone3:
    """Tests for report generation."""

    def test_report_structure(self) -> None:
        """report contains rankings, alerts, and recommendations keys."""
        report = _store_and_report("BL-01", "/tmp/test_m3_struct")
        assert "rankings" in report, "missing 'rankings' key"
        assert "alerts" in report, "missing 'alerts' key"
        assert "recommendations" in report, "missing 'recommendations' key"
        assert isinstance(report["rankings"], list)
        assert isinstance(report["alerts"], list)
        assert isinstance(report["recommendations"], list)

    def test_rankings_sorted_ascending(self) -> None:
        """rankings are sorted ascending by remaining_life_pct."""
        report = _store_and_report("BL-01", "/tmp/test_m3_sort")
        rankings = report["rankings"]
        assert len(rankings) == 3
        life_values = [r["remaining_life_pct"] for r in rankings]
        assert life_values == sorted(life_values), (
            f"rankings not sorted ascending: {life_values}"
        )
        assert rankings[0]["splice_id"] == "S002", (
            f"expected S002 first (lowest life), got {rankings[0]['splice_id']}"
        )

    def test_bl02_alert_generated(self) -> None:
        """bl-02 report alerts include s004 which is below 30 percent."""
        report = _store_and_report("BL-02", "/tmp/test_m3_alert")
        alert_ids = [a["splice_id"] for a in report["alerts"]]
        assert "S004" in alert_ids, (
            f"S004 should be in alerts (remaining < 30%), got {alert_ids}"
        )

    def test_bl02_recommendation(self) -> None:
        """bl-02 report recommends tension reduction for s004."""
        report = _store_and_report("BL-02", "/tmp/test_m3_rec")
        rec_ids = [r["splice_id"] for r in report["recommendations"]]
        assert "S004" in rec_ids, (
            f"S004 should have a recommendation (D > 0.7), got {rec_ids}"
        )
        s004_rec = next(r for r in report["recommendations"] if r["splice_id"] == "S004")
        assert abs(s004_rec["reduce_tension_pct"] - 8.3) < 0.2, (
            f"S004 reduce_tension_pct {s004_rec['reduce_tension_pct']} "
            f"not near expected 8.3"
        )
