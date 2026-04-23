"""Milestone 2: fatigue computation via the compute subcommand."""
import json
import subprocess
from pathlib import Path

BINARY = "/app/bin/splice-tracker"
DB_M2 = "/tmp/test_m2_db"


def _setup_and_compute(belt_id, db_path=DB_M2):
    """Store data and run compute for the given belt, return parsed JSON array."""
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
    out_path = f"/tmp/fatigue_{belt_id}.json"
    subprocess.run(
        [
            BINARY, "compute",
            "--db", db_path,
            "--belt", belt_id,
            "--output", out_path,
        ],
        check=True,
        capture_output=True,
    )
    return json.loads(Path(out_path).read_text())


class TestMilestone2:
    """Tests for fatigue computation."""

    def test_compute_output_structure(self) -> None:
        """compute output is a json array of objects with required keys."""
        data = _setup_and_compute("BL-01")
        assert isinstance(data, list), "compute output is not a JSON array"
        assert len(data) == 3, f"expected 3 splice entries, got {len(data)}"
        for entry in data:
            assert "splice_id" in entry
            assert "damage" in entry
            assert "remaining_life_pct" in entry

    def test_bl01_vulcanized_damage(self) -> None:
        """vulcanized splice s001 on bl-01 has expected fatigue damage."""
        data = _setup_and_compute("BL-01")
        s001 = next(e for e in data if e["splice_id"] == "S001")
        assert abs(s001["damage"] - 0.0307) < 0.005, (
            f"S001 damage {s001['damage']} not near expected 0.0307"
        )
        assert abs(s001["remaining_life_pct"] - 96.93) < 0.5, (
            f"S001 remaining_life_pct {s001['remaining_life_pct']} not near 96.93"
        )

    def test_bl01_mechanical_higher_damage(self) -> None:
        """mechanical splice s002 accumulates more damage than vulcanized s001."""
        data = _setup_and_compute("BL-01")
        s001 = next(e for e in data if e["splice_id"] == "S001")
        s002 = next(e for e in data if e["splice_id"] == "S002")
        assert s002["damage"] > s001["damage"], (
            f"mechanical S002 damage {s002['damage']} should exceed "
            f"vulcanized S001 damage {s001['damage']}"
        )

    def test_bl02_temperature_correction(self) -> None:
        """bl-02 s004 (mechanical, high-temp readings) has damage above 0.7."""
        data = _setup_and_compute("BL-02", db_path="/tmp/test_m2_bl02")
        s004 = next(e for e in data if e["splice_id"] == "S004")
        assert s004["damage"] > 0.7, (
            f"S004 damage {s004['damage']} should exceed 0.7 with "
            f"temperature correction on BL-02"
        )

    def test_spike_amplifies_damage(self) -> None:
        """bl-01 spike at 120000 n causes s001 damage to exceed a no-spike baseline."""
        # BL-01 has 19 readings at 48000 N and 1 spike at 120000 N.
        # Without the spike, 20 readings at 48000 N on vulcanized (area=24000):
        #   stress=2.0, N_f=(15/2)^4=3164.0625, D_nospark=20/3164.0625=0.00632
        # With the spike included and 2x multiplier, D should be well above 0.00632.
        data = _setup_and_compute("BL-01", db_path="/tmp/test_m2_spike")
        s001 = next(e for e in data if e["splice_id"] == "S001")
        no_spike_damage = 20.0 / 3164.0625
        assert s001["damage"] > no_spike_damage * 1.5, (
            f"S001 damage {s001['damage']} not significantly above "
            f"no-spike baseline {no_spike_damage:.6f} — spike amplification missing"
        )

    def test_remaining_life_clamped(self) -> None:
        """remaining_life_pct is non-negative even when damage exceeds 1."""
        data = _setup_and_compute("BL-02", db_path="/tmp/test_m2_clamp")
        for entry in data:
            assert entry["remaining_life_pct"] >= 0, (
                f"{entry['splice_id']} remaining_life_pct is negative"
            )
