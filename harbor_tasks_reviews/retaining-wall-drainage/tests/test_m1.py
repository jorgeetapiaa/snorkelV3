"""tests for milestone 1: derby schema design and csv loading."""
import math
import os
import subprocess


class TestMilestone1:
    """milestone 1: build the derby schema and load /app/data into it."""

    def test_drainage_cli_binary_exists(self, derby) -> None:
        """drainage-cli binary lives at /app/bin/drainage-cli and is executable."""
        path = "/app/bin/drainage-cli"
        assert os.path.isfile(path), f"missing {path}"
        assert os.access(path, os.X_OK), f"{path} not executable"

    def test_drainage_cli_is_compiled_native_binary(self, derby) -> None:
        """drainage-cli must be a compiled native binary, not a shell, python, or jar wrapper."""
        path = "/app/bin/drainage-cli"
        with open(path, "rb") as f:
            head = f.read(64)
        assert not head.startswith(b"#!"), (
            f"{path} starts with shebang ({head[:32]!r}); it must be a compiled native binary, "
            f"not a script or interpreted wrapper"
        )
        assert head[:4] == b"\x7fELF", (
            f"{path} is not an ELF binary (got magic {head[:4]!r})"
        )
        assert head[4] in (1, 2), (
            f"{path} ELF class byte {head[4]} is not ELFCLASS32 (1) or ELFCLASS64 (2)"
        )
        assert head[5] in (1, 2), (
            f"{path} ELF data byte {head[5]} is not a valid endianness"
        )
        e_type = head[16] | (head[17] << 8) if head[5] == 1 else head[17] | (head[16] << 8)
        assert e_type in (2, 3), (
            f"{path} ELF e_type={e_type} is not ET_EXEC (2) or ET_DYN (3); "
            f"it must be a compiled executable, not a relocatable object or other artefact"
        )

    def test_derby_database_created(self, derby) -> None:
        """derby database directory exists at /app/drainage.db."""
        assert os.path.isdir("/app/drainage.db"), "derby database not initialized at /app/drainage.db"

    def test_walls_table_loaded(self, derby) -> None:
        """walls table holds every row from walls.csv with the required columns."""
        rows = derby.export(
            "SELECT wall_id, wall_type, height_m, wall_length_m, stem_thickness_m, "
            "base_width_m, backfill_width_m, critical_height_m FROM walls ORDER BY wall_id",
            "/tmp/_t_walls.csv",
        )
        assert len(rows) == 30, f"expected 30 walls, got {len(rows)}"
        ids = [r[0] for r in rows]
        assert ids[0] == "W001" and ids[-1] == "W030"
        for r in rows:
            assert r[1] in ("cantilever", "gravity")
            assert float(r[2]) > 0  # height
            assert float(r[3]) > 0  # wall_length
            assert float(r[6]) > 0  # backfill_width
            assert float(r[7]) > 0  # critical_height

    def test_dependent_tables_loaded(self, derby) -> None:
        """backfill_soils, drainage_aggregates, pipe_drains, weep_holes each have a row per wall with the required columns."""
        for table, cols in (
            ("backfill_soils", "wall_id, k_sat_m_per_s, specific_yield, unit_weight_kn_per_m3"),
            ("drainage_aggregates", "wall_id, thickness_m, k_agg_m_per_s"),
            ("pipe_drains", "wall_id, diameter_m, slope, manning_n"),
            ("weep_holes", "wall_id, spacing_m, diameter_m, discharge_coeff"),
        ):
            rows = derby.export(
                f"SELECT {cols} FROM {table} ORDER BY wall_id",
                f"/tmp/_t_{table}.csv",
            )
            assert len(rows) == 30, f"{table} has {len(rows)} rows, expected 30"
            ids = {r[0] for r in rows}
            assert ids == {f"W{i:03d}" for i in range(1, 31)}, f"{table} wall_id set mismatch"
            for r in rows[:3]:
                for value in r[1:]:
                    float(value)  # parses

    def test_design_storms_loaded(self, derby) -> None:
        """design_storms holds the hyetograph rows for every wall."""
        rows = derby.export(
            "SELECT wall_id, time_hr, intensity_mm_per_hr FROM design_storms ORDER BY wall_id, time_hr",
            "/tmp/_t_storms.csv",
        )
        assert len(rows) == 270, f"expected 30 walls × 9 points = 270 rows, got {len(rows)}"
        wall_to_count: dict[str, int] = {}
        for r in rows:
            wall_to_count[r[0]] = wall_to_count.get(r[0], 0) + 1
            float(r[1])
            assert float(r[2]) >= 0
        assert set(wall_to_count) == {f"W{i:03d}" for i in range(1, 31)}
        assert all(c == 9 for c in wall_to_count.values())

    def test_load_subcommand_restores_deleted_rows(self, derby) -> None:
        """drainage-cli load is invocable and restores rows after they have been deleted from a leaf table."""
        wid = "W007"
        snapshot = derby.export(
            f"SELECT wall_id, spacing_m, diameter_m, discharge_coeff FROM weep_holes WHERE wall_id='{wid}'",
            "/tmp/_t_wh_snapshot.csv",
        )
        assert len(snapshot) == 1, f"expected one weep_holes row for {wid}, got {len(snapshot)}"
        try:
            derby.exec(f"DELETE FROM weep_holes WHERE wall_id='{wid}'")
            assert derby.count("weep_holes") == 29, "delete did not remove the row"
            subprocess.run(
                ["/app/bin/drainage-cli", "load"], check=True, timeout=300
            )
            assert derby.count("weep_holes") == 30, (
                "drainage-cli load did not restore weep_holes to 30 rows"
            )
            restored = derby.export(
                f"SELECT wall_id, spacing_m, diameter_m, discharge_coeff FROM weep_holes WHERE wall_id='{wid}'",
                "/tmp/_t_wh_restored.csv",
            )
            assert len(restored) == 1, f"row for {wid} not restored"
            for before, after in zip(snapshot[0][1:], restored[0][1:]):
                assert float(before) == float(after), (
                    f"restored value differs: before={before}, after={after}"
                )
        finally:
            subprocess.run(
                ["/app/bin/drainage-cli", "load"], check=True, timeout=300
            )

    def test_load_subcommand_restores_drifted_rows_across_tables(self, derby) -> None:
        """drainage-cli load is re-runnable: modified values across multiple tables must be restored to the CSV state."""
        wid = "W005"
        # Snapshot the original CSV-backed values from each table.
        original = {
            "walls.height_m": float(
                derby.scalar(f"SELECT height_m FROM walls WHERE wall_id='{wid}'")
            ),
            "backfill_soils.k_sat_m_per_s": float(
                derby.scalar(f"SELECT k_sat_m_per_s FROM backfill_soils WHERE wall_id='{wid}'")
            ),
            "drainage_aggregates.thickness_m": float(
                derby.scalar(f"SELECT thickness_m FROM drainage_aggregates WHERE wall_id='{wid}'")
            ),
            "pipe_drains.diameter_m": float(
                derby.scalar(f"SELECT diameter_m FROM pipe_drains WHERE wall_id='{wid}'")
            ),
            "design_storms.intensity_mm_per_hr": float(
                derby.scalar(
                    f"SELECT intensity_mm_per_hr FROM design_storms "
                    f"WHERE wall_id='{wid}' AND time_hr=2.0"
                )
            ),
        }
        try:
            # Drift each value to something unmistakably different from the source CSV.
            derby.exec(f"UPDATE walls SET height_m=99.99 WHERE wall_id='{wid}'")
            derby.exec(f"UPDATE backfill_soils SET k_sat_m_per_s=9.99e-9 WHERE wall_id='{wid}'")
            derby.exec(f"UPDATE drainage_aggregates SET thickness_m=0.0009 WHERE wall_id='{wid}'")
            derby.exec(f"UPDATE pipe_drains SET diameter_m=0.0007 WHERE wall_id='{wid}'")
            derby.exec(
                f"UPDATE design_storms SET intensity_mm_per_hr=999.9 "
                f"WHERE wall_id='{wid}' AND time_hr=2.0"
            )
            assert math.isclose(
                float(derby.scalar(f"SELECT height_m FROM walls WHERE wall_id='{wid}'")),
                99.99, rel_tol=1e-9,
            ), "drift did not apply to walls"
            # Re-run load — it must restore every drifted row to the CSV-backed value.
            subprocess.run(
                ["/app/bin/drainage-cli", "load"], check=True, timeout=300
            )
            restored = {
                "walls.height_m": float(
                    derby.scalar(f"SELECT height_m FROM walls WHERE wall_id='{wid}'")
                ),
                "backfill_soils.k_sat_m_per_s": float(
                    derby.scalar(f"SELECT k_sat_m_per_s FROM backfill_soils WHERE wall_id='{wid}'")
                ),
                "drainage_aggregates.thickness_m": float(
                    derby.scalar(f"SELECT thickness_m FROM drainage_aggregates WHERE wall_id='{wid}'")
                ),
                "pipe_drains.diameter_m": float(
                    derby.scalar(f"SELECT diameter_m FROM pipe_drains WHERE wall_id='{wid}'")
                ),
                "design_storms.intensity_mm_per_hr": float(
                    derby.scalar(
                        f"SELECT intensity_mm_per_hr FROM design_storms "
                        f"WHERE wall_id='{wid}' AND time_hr=2.0"
                    )
                ),
            }
            for column, before in original.items():
                assert math.isclose(
                    restored[column], before, rel_tol=1e-9, abs_tol=1e-12
                ), (
                    f"drainage-cli load did not restore {column}: was {before}, "
                    f"drift remained at {restored[column]}"
                )
        finally:
            subprocess.run(
                ["/app/bin/drainage-cli", "load"], check=True, timeout=300
            )
