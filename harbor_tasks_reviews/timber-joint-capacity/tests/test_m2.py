"""tests for milestone 2: capacity computation and bay load redistribution."""
import json
import shutil
import subprocess
from pathlib import Path


BINARY = "/app/joint_assess"
ALL_JOINT_IDS = ["J001", "J002", "J003", "J004", "J005", "J006", "J007", "J008"]


def setup_and_analyze():
    """store surveys and run analyze."""
    subprocess.run([BINARY, "store"], capture_output=True, timeout=30)
    subprocess.run([BINARY, "analyze"], capture_output=True, timeout=60)


def load_analysis(joint_id):
    """load analysis JSON for a given joint."""
    path = Path(f"/app/output/analysis/{joint_id}.json")
    assert path.exists(), f"analysis file not found: {path}"
    return json.loads(path.read_text())


class TestMilestone2:
    """tests for milestone 2: degraded capacity computation with bay redistribution."""

    def test_analysis_files_created(self):
        """verify analyze creates a JSON file for each stored joint."""
        setup_and_analyze()
        for jid in ["J001", "J002", "J003", "J004", "J005", "J006", "J007", "J008"]:
            path = Path(f"/app/output/analysis/{jid}.json")
            assert path.exists(), f"missing analysis file for {jid}"

    def test_analysis_contains_required_fields(self):
        """verify each analysis file has all capacity and redistribution fields."""
        setup_and_analyze()
        data = load_analysis("J001")
        for field in ["net_section_area_sqin", "shear_capacity_lbs",
                       "bearing_capacity_lbs", "peg_capacity_lbs",
                       "redistributed_load_lbs"]:
            assert field in data, f"missing field: {field}"

    def test_net_section_area_j001(self):
        """verify net section area for j001: 8*10 - 2.5*6 - 0.5*2 = 64.0."""
        setup_and_analyze()
        data = load_analysis("J001")
        assert abs(data["net_section_area_sqin"] - 64.0) < 0.1, (
            f"J001 net section expected 64.0, got {data['net_section_area_sqin']}"
        )

    def test_shear_capacity_j001(self):
        """verify shear capacity for j001: 180 * 32 * 1.0 * 1.0 = 5760.0."""
        setup_and_analyze()
        data = load_analysis("J001")
        assert abs(data["shear_capacity_lbs"] - 5760.0) < 1.0, (
            f"J001 shear expected 5760.0, got {data['shear_capacity_lbs']}"
        )

    def test_bearing_capacity_j001(self):
        """verify bearing capacity for j001: 570 * 20 * 1.0 * 1.0 = 11400.0."""
        setup_and_analyze()
        data = load_analysis("J001")
        assert abs(data["bearing_capacity_lbs"] - 11400.0) < 1.0, (
            f"J001 bearing expected 11400.0, got {data['bearing_capacity_lbs']}"
        )

    def test_peg_capacity_j001(self):
        """verify peg capacity for j001 uses governing eym minimum across 2 pegs."""
        setup_and_analyze()
        data = load_analysis("J001")
        assert abs(data["peg_capacity_lbs"] - 29359.6) < 10.0, (
            f"J001 peg capacity expected ~29359.6, got {data['peg_capacity_lbs']}"
        )

    def test_moisture_factor_applied_j003(self):
        """verify moisture factor 0.8 applied for j003 with 22% moisture."""
        setup_and_analyze()
        data = load_analysis("J003")
        assert abs(data["shear_capacity_lbs"] - 1728.0) < 1.0, (
            f"J003 shear expected 1728.0 (moisture adjusted), got {data['shear_capacity_lbs']}"
        )

    def test_moisture_factor_applied_to_bearing_and_peg_j003(self):
        """verify moisture factor 0.8 also scales bearing and peg capacities for j003."""
        setup_and_analyze()
        data = load_analysis("J003")
        assert abs(data["bearing_capacity_lbs"] - 5472.0) < 1.0, (
            f"J003 bearing expected 5472.0 (570*12*0.8), got {data['bearing_capacity_lbs']}"
        )
        assert abs(data["peg_capacity_lbs"] - 5871.9) < 5.0, (
            f"J003 peg expected ~5871.9 (moisture adjusted), got {data['peg_capacity_lbs']}"
        )

    def test_load_duration_factor_j002(self):
        """verify load duration factor 0.9 applied for j002."""
        setup_and_analyze()
        data = load_analysis("J002")
        assert abs(data["shear_capacity_lbs"] - 2187.0) < 1.0, (
            f"J002 shear expected 2187.0 (LDF=0.9), got {data['shear_capacity_lbs']}"
        )

    def test_load_duration_factor_applied_to_bearing_and_peg_j002(self):
        """verify load duration factor 0.9 also scales bearing and peg capacities for j002."""
        setup_and_analyze()
        data = load_analysis("J002")
        assert abs(data["bearing_capacity_lbs"] - 3780.0) < 1.0, (
            f"J002 bearing expected 3780.0 (350*12*0.9), got {data['bearing_capacity_lbs']}"
        )
        assert abs(data["peg_capacity_lbs"] - 9127.5) < 5.0, (
            f"J002 peg expected ~9127.5 (LDF adjusted), got {data['peg_capacity_lbs']}"
        )

    def test_severe_decay_j004(self):
        """verify net section for severely decayed j004: 48-18-10 = 20.0."""
        setup_and_analyze()
        data = load_analysis("J004")
        assert abs(data["net_section_area_sqin"] - 20.0) < 0.1, (
            f"J004 net section expected 20.0, got {data['net_section_area_sqin']}"
        )

    def test_redistributed_load_bay_a_proportional(self):
        """verify bay a distributes load proportionally with no yield failures."""
        setup_and_analyze()
        # Bay A: J001(64.0), J005(98.4), J006(64.375), total_net=226.775, load=14500
        d1 = load_analysis("J001")
        d5 = load_analysis("J005")
        d6 = load_analysis("J006")
        assert abs(d1["redistributed_load_lbs"] - 4092.6) < 5.0, (
            f"J001 redistributed load expected ~4092.6, got {d1['redistributed_load_lbs']}"
        )
        assert abs(d5["redistributed_load_lbs"] - 6291.9) < 5.0, (
            f"J005 redistributed load expected ~6291.9, got {d5['redistributed_load_lbs']}"
        )
        total = d1["redistributed_load_lbs"] + d5["redistributed_load_lbs"] + d6["redistributed_load_lbs"]
        assert abs(total - 14500.0) < 1.0, (
            f"Bay A total redistributed load should be 14500, got {total}"
        )

    def test_redistributed_load_bay_b_iterative_yield(self):
        """verify bay b iterative yield: j002 and j007 fail first, excess goes to j003."""
        setup_and_analyze()
        # Bay B: J002(35), J003(22), J007(48.8), load=7800
        # Initial: J002=2579.4(cap 2187), J007=3599.6(cap 3528) both fail
        # Excess 463.1 goes to J003 → 1621.9+463.1=2085.0 (also exceeds cap 1728)
        d3 = load_analysis("J003")
        assert abs(d3["redistributed_load_lbs"] - 2085.0) < 5.0, (
            f"J003 redistributed load expected ~2085.0 after yield excess, got {d3['redistributed_load_lbs']}"
        )

    def test_redistributed_load_bay_c_both_fail(self):
        """verify bay c where both joints fail immediately in proportional distribution."""
        setup_and_analyze()
        # Bay C: J004(20.0), J008(31.8), total_net=51.8, load=7200
        d4 = load_analysis("J004")
        d8 = load_analysis("J008")
        assert abs(d4["redistributed_load_lbs"] - 2780.7) < 5.0, (
            f"J004 redistributed load expected ~2780.7, got {d4['redistributed_load_lbs']}"
        )
        assert abs(d8["redistributed_load_lbs"] - 4419.3) < 5.0, (
            f"J008 redistributed load expected ~4419.3, got {d8['redistributed_load_lbs']}"
        )

    def test_analyze_reads_ingested_data_from_lmdb(self):
        """verify analyze sources surveys/bays from LMDB by moving the JSON dirs aside."""
        subprocess.run([BINARY, "store"], capture_output=True, timeout=30)
        for jid in ALL_JOINT_IDS:
            p = Path(f"/app/output/analysis/{jid}.json")
            if p.exists():
                p.unlink()

        renames = []
        for dname in ["surveys", "bays"]:
            src = Path(f"/app/data/{dname}")
            dst = Path(f"/tmp/{dname}_m2_bk")
            if src.exists():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.move(str(src), str(dst))
                renames.append((src, dst))

        try:
            result = subprocess.run(
                [BINARY, "analyze"], capture_output=True, text=True, timeout=60
            )
            produced = [
                jid for jid in ALL_JOINT_IDS
                if Path(f"/app/output/analysis/{jid}.json").exists()
            ]
            assert len(produced) == len(ALL_JOINT_IDS), (
                f"analyze produced {produced} with source JSON dirs moved aside — "
                "analyze appears to be reading /app/data/surveys or /app/data/bays "
                f"directly instead of LMDB (rc={result.returncode}, stderr={result.stderr[:300]!r})"
            )
        finally:
            for src, dst in renames:
                if src.exists():
                    shutil.rmtree(src)
                if dst.exists():
                    shutil.move(str(dst), str(src))
