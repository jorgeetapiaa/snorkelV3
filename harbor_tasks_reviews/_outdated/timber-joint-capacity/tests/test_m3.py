"""tests for milestone 3: report with bay-level analysis and yield redistribution."""
import json
import shutil
import subprocess
from pathlib import Path


BINARY = "/app/joint_assess"
REPORT_PATH = "/app/output/report.json"


def setup_full():
    """store, analyze, and generate report."""
    subprocess.run([BINARY, "store"], capture_output=True, timeout=30)
    subprocess.run([BINARY, "analyze"], capture_output=True, timeout=60)
    subprocess.run([BINARY, "report"], capture_output=True, timeout=60)


def load_report():
    """load the report JSON object."""
    path = Path(REPORT_PATH)
    assert path.exists(), f"report not found at {REPORT_PATH}"
    return json.loads(path.read_text())


class TestMilestone3:
    """tests for milestone 3: joint adequacy report with bay summary."""

    def test_report_file_exists(self):
        """verify report.json is created at /app/output/report.json."""
        setup_full()
        assert Path(REPORT_PATH).exists()

    def test_report_structure_has_joints_and_bay_summary(self):
        """verify report is a json object with joints array and bay_summary array."""
        setup_full()
        report = load_report()
        assert "joints" in report, "report missing 'joints' key"
        assert "bay_summary" in report, "report missing 'bay_summary' key"
        assert isinstance(report["joints"], list)
        assert isinstance(report["bay_summary"], list)

    def test_report_contains_all_joints(self):
        """verify joints array contains entries for all 8 joints."""
        setup_full()
        joints = load_report()["joints"]
        assert len(joints) == 8, f"expected 8 entries, got {len(joints)}"
        ids = {e["joint_id"] for e in joints}
        for jid in ["J001", "J002", "J003", "J004", "J005", "J006", "J007", "J008"]:
            assert jid in ids, f"{jid} missing from report"

    def test_report_sorted_by_capacity_ratio(self):
        """verify joints are sorted ascending by capacity_ratio."""
        setup_full()
        joints = load_report()["joints"]
        ratios = [e["capacity_ratio"] for e in joints]
        assert ratios == sorted(ratios), f"not sorted ascending: {ratios}"

    def test_report_entry_fields(self):
        """verify each joint entry has required fields including bay_id."""
        setup_full()
        joints = load_report()["joints"]
        for entry in joints:
            for field in ["joint_id", "bay_id", "redistributed_load_lbs",
                           "capacity_ratio", "intervention", "monitor"]:
                assert field in entry, (
                    f"missing field {field} in entry {entry.get('joint_id')}"
                )

    def test_capacity_ratio_uses_redistributed_load(self):
        """verify capacity_ratio is governing capacity / redistributed load."""
        setup_full()
        joints = load_report()["joints"]
        j001 = next(e for e in joints if e["joint_id"] == "J001")
        assert abs(j001["capacity_ratio"] - 1.407) < 0.05, (
            f"J001 ratio expected ~1.407 (5760/4092.6), got {j001['capacity_ratio']}"
        )

    def test_capacity_ratio_rounded_to_three_decimals(self):
        """verify capacity_ratio is rounded to exactly three decimal places for every joint."""
        setup_full()
        joints = load_report()["joints"]
        assert len(joints) >= 1
        for entry in joints:
            value = entry["capacity_ratio"]
            scaled = value * 1000.0
            assert abs(scaled - round(scaled)) < 1e-6, (
                f"capacity_ratio {value} for {entry['joint_id']} is not rounded to 3 decimals"
            )

    def test_classification_adequate_j005(self):
        """verify j005 classified as adequate with ratio >= 1.5."""
        setup_full()
        joints = load_report()["joints"]
        # J005: cap=9500/demand=6291.9 → ratio=1.510 → adequate
        j005 = next(e for e in joints if e["joint_id"] == "J005")
        assert j005["intervention"] == "adequate", (
            f"J005 expected adequate (ratio ~1.510), got {j005['intervention']}"
        )
        assert j005["capacity_ratio"] >= 1.5

    def test_classification_sister_j001(self):
        """verify j001 classified as sister with ratio between 1.0 and 1.5."""
        setup_full()
        joints = load_report()["joints"]
        # J001: cap=5760/demand=4092.6 → ratio=1.407 → sister
        j001 = next(e for e in joints if e["joint_id"] == "J001")
        assert j001["intervention"] == "sister", (
            f"J001 expected sister (ratio ~1.407), got {j001['intervention']}"
        )
        assert 1.0 <= j001["capacity_ratio"] < 1.5

    def test_classification_steel_connector(self):
        """verify steel_connector classification for bay b joints with 0.6 <= ratio < 1.0."""
        setup_full()
        joints = load_report()["joints"]
        # J002: cap=2187/demand=2579.4 → ratio=0.848 → steel_connector
        j002 = next(e for e in joints if e["joint_id"] == "J002")
        assert j002["intervention"] == "steel_connector", (
            f"J002 expected steel_connector (ratio 0.848), got {j002['intervention']}"
        )
        assert 0.6 <= j002["capacity_ratio"] < 1.0

    def test_classification_dutchman_j008(self):
        """verify j008 classified as dutchman_replace with ratio below 0.6."""
        setup_full()
        joints = load_report()["joints"]
        # J008: cap=2100/demand=4419.3 → ratio=0.475 → dutchman_replace
        j008 = next(e for e in joints if e["joint_id"] == "J008")
        assert j008["intervention"] == "dutchman_replace", (
            f"J008 expected dutchman_replace, got {j008['intervention']}"
        )
        assert j008["capacity_ratio"] < 0.6

    def test_monitor_true_when_decay_exceeds_threshold(self):
        """verify monitor is true for j002 where decay exceeds 15% of smaller dimension."""
        setup_full()
        joints = load_report()["joints"]
        j002 = next(e for e in joints if e["joint_id"] == "J002")
        assert j002["monitor"] is True, (
            "J002 monitor should be true (decay 1.0 > 0.15 * 6.0 = 0.9)"
        )

    def test_monitor_false_when_decay_below_threshold(self):
        """verify monitor is false for j001 where decay is below 15% threshold."""
        setup_full()
        joints = load_report()["joints"]
        j001 = next(e for e in joints if e["joint_id"] == "J001")
        assert j001["monitor"] is False, (
            "J001 monitor should be false (decay 0.5 < 0.15 * 8.0 = 1.2)"
        )

    def test_bay_summary_count(self):
        """verify bay_summary contains entries for all 3 bays."""
        setup_full()
        summary = load_report()["bay_summary"]
        assert len(summary) == 3, f"expected 3 bay summaries, got {len(summary)}"
        bay_ids = {e["bay_id"] for e in summary}
        assert bay_ids == {"A", "B", "C"}, f"expected bays A,B,C, got {bay_ids}"

    def test_bay_a_adequate(self):
        """verify bay a is adequate since all joints have capacity above demand."""
        setup_full()
        summary = load_report()["bay_summary"]
        bay_a = next(s for s in summary if s["bay_id"] == "A")
        assert bay_a["adequate"] is True, "Bay A should be adequate"
        assert abs(bay_a["design_load_lbs"] - 14500) < 1.0

    def test_bay_b_inadequate(self):
        """verify bay b is inadequate after iterative yield of all three joints."""
        setup_full()
        summary = load_report()["bay_summary"]
        bay_b = next(s for s in summary if s["bay_id"] == "B")
        assert bay_b["adequate"] is False, "Bay B should be inadequate"
        # total carried = 2187 + 1728 + 3528 = 7443 < 7800
        assert abs(bay_b["total_carried_lbs"] - 7443.0) < 5.0, (
            f"Bay B total carried expected ~7443, got {bay_b['total_carried_lbs']}"
        )

    def test_bay_c_severe_deficit(self):
        """verify bay c has severe load deficit with both joints failed."""
        setup_full()
        summary = load_report()["bay_summary"]
        bay_c = next(s for s in summary if s["bay_id"] == "C")
        assert bay_c["adequate"] is False, "Bay C should be inadequate"
        # total carried = 1468.8 + 2100 = 3568.8 < 7200
        assert abs(bay_c["total_carried_lbs"] - 3568.8) < 5.0, (
            f"Bay C total carried expected ~3568.8, got {bay_c['total_carried_lbs']}"
        )

    def test_report_reads_ingested_data_from_lmdb(self):
        """verify report sources surveys/bays from LMDB by moving the JSON dirs aside before running report."""
        subprocess.run([BINARY, "store"], capture_output=True, timeout=30)
        subprocess.run([BINARY, "analyze"], capture_output=True, timeout=60)
        if Path(REPORT_PATH).exists():
            Path(REPORT_PATH).unlink()

        renames = []
        for dname in ["surveys", "bays"]:
            src = Path(f"/app/data/{dname}")
            dst = Path(f"/tmp/{dname}_m3_bk")
            if src.exists():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.move(str(src), str(dst))
                renames.append((src, dst))

        try:
            result = subprocess.run(
                [BINARY, "report"], capture_output=True, text=True, timeout=60
            )
            assert Path(REPORT_PATH).exists(), (
                f"report did not generate {REPORT_PATH} with source JSON dirs moved aside — "
                f"report may need those JSONs instead of LMDB (rc={result.returncode}, stderr={result.stderr[:300]!r})"
            )
            data = json.loads(Path(REPORT_PATH).read_text())
            joints = data.get("joints", [])
            bays = data.get("bay_summary", [])
            assert len(joints) == 8 and len(bays) == 3, (
                f"report produced {len(joints)} joints and {len(bays)} bays with source JSON dirs "
                "moved aside — report may be reading /app/data/surveys or /app/data/bays directly "
                "instead of LMDB"
            )
        finally:
            for src, dst in renames:
                if src.exists():
                    shutil.rmtree(src)
                if dst.exists():
                    shutil.move(str(dst), str(src))
