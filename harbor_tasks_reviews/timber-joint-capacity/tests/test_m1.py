"""tests for milestone 1: LMDB storage with store and list subcommands."""
import os
import subprocess
from pathlib import Path

import lmdb

BINARY = "/app/joint_assess"
DB_PATH = "/app/db/joints.lmdb"
EXPECTED_JOINT_IDS = ["J001", "J002", "J003", "J004", "J005", "J006", "J007", "J008"]


def run_cmd(args):
    """run the joint_assess binary with given arguments."""
    result = subprocess.run(
        [BINARY] + args,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result


class TestMilestone1:
    """tests for milestone 1: LMDB storage and retrieval."""

    def test_binary_exists(self):
        """verify the compiled binary exists at /app/joint_assess."""
        assert Path(BINARY).exists(), f"{BINARY} does not exist"
        assert Path(BINARY).stat().st_mode & 0o111, f"{BINARY} is not executable"

    def test_binary_built_from_ada_project_with_lmdb_binding(self):
        """verify /app/joint_assess is the gprbuild output of /app/src/joint_assess.gpr
        and links the lmdb_thin binding — not a shell or python wrapper that
        bypasses the Ada toolchain."""
        binary = Path(BINARY)
        assert binary.exists(), f"{BINARY} missing"

        # 1. Real ELF executable, not a #!/usr/bin/env script.
        with open(binary, "rb") as f:
            magic = f.read(4)
        assert magic == b"\x7fELF", (
            f"{BINARY} is not an ELF binary (header={magic!r}); the instruction "
            "requires an Ada CLI built from /app/src/ via gprbuild, not a "
            "wrapper script"
        )

        # 2. gprbuild artifacts must be present in the project's Object_Dir
        #    (joint_assess.gpr declares Object_Dir = "obj"), proving the Ada
        #    project file was actually used to compile main.adb.
        obj_dir = Path("/app/src/obj")
        assert obj_dir.is_dir(), (
            f"expected gprbuild object dir at {obj_dir} (per joint_assess.gpr); "
            "the binary was not produced by the Ada project file"
        )
        ali_files = {p.name for p in obj_dir.glob("*.ali")}
        assert "main.ali" in ali_files, (
            f"main.ali missing under {obj_dir} (found: {sorted(ali_files)}) — "
            "main.adb was not compiled by gprbuild"
        )

        # 3. The LMDB binding shipped at /app/src/lmdb_thin.ads must have been
        #    compiled and consumed by the build, not bypassed.
        assert "lmdb_thin.ali" in ali_files, (
            f"lmdb_thin.ali missing under {obj_dir} (found: {sorted(ali_files)}) "
            "— the LMDB binding from /app/src/lmdb_thin.ads was not used by the build"
        )

        # 4. The linked binary must dynamically resolve liblmdb at runtime,
        #    confirming the Ada->C LMDB calls go through the shipped binding.
        ldd = subprocess.run(
            ["ldd", BINARY], capture_output=True, text=True, timeout=10
        )
        assert ldd.returncode == 0, (
            f"ldd {BINARY} failed: {ldd.stderr}"
        )
        assert "liblmdb" in ldd.stdout.lower(), (
            f"{BINARY} does not link against liblmdb — the lmdb_thin binding "
            f"is not actually driving storage. ldd output:\n{ldd.stdout}"
        )

    def test_store_runs_successfully(self):
        """verify store subcommand completes without error."""
        result = run_cmd(["store"])
        assert result.returncode == 0, f"store failed: {result.stderr}"

    def test_lmdb_database_created(self):
        """verify LMDB database file exists after store."""
        run_cmd(["store"])
        assert Path(DB_PATH).exists(), f"LMDB database not found at {DB_PATH}"

    def test_list_returns_all_joint_ids(self):
        """verify list prints all 8 stored joint IDs."""
        run_cmd(["store"])
        result = run_cmd(["list"])
        assert result.returncode == 0, f"list failed: {result.stderr}"
        ids = [line.strip() for line in result.stdout.strip().split("\n") if line.strip()]
        assert len(ids) == 8, f"expected 8 joint IDs, got {len(ids)}"
        for jid in ["J001", "J002", "J003", "J004", "J005", "J006", "J007", "J008"]:
            assert jid in ids, f"{jid} not in list output"

    def test_list_sorted_alphabetically(self):
        """verify list output is sorted alphabetically."""
        run_cmd(["store"])
        result = run_cmd(["list"])
        ids = [line.strip() for line in result.stdout.strip().split("\n") if line.strip()]
        assert ids == sorted(ids), f"IDs not sorted: {ids}"

    def test_store_persists_joint_records_inside_lmdb(self):
        """verify store writes joint records into LMDB, not just creating an empty file."""
        run_cmd(["store"])
        subdir = os.path.isdir(DB_PATH)
        env = lmdb.open(DB_PATH, subdir=subdir, readonly=True, lock=False, max_dbs=8)
        keys = []
        values_blob_parts = []
        try:
            with env.begin() as txn:
                for k, v in txn.cursor():
                    keys.append(k.decode("utf-8", errors="replace"))
                    values_blob_parts.append(v.decode("utf-8", errors="replace"))
        finally:
            env.close()
        assert len(keys) >= len(EXPECTED_JOINT_IDS), (
            f"LMDB only has {len(keys)} entries; "
            f"expected at least {len(EXPECTED_JOINT_IDS)} joint records"
        )
        blob = "\n".join(values_blob_parts)
        for jid in EXPECTED_JOINT_IDS:
            assert jid in blob or any(jid in k for k in keys), (
                f"{jid} not found anywhere in LMDB keys or values — "
                "store may not be writing joint data into LMDB"
            )

    def test_store_persists_bay_records_inside_lmdb(self):
        """verify store also ingests bay JSON files into LMDB alongside surveys."""
        run_cmd(["store"])
        subdir = os.path.isdir(DB_PATH)
        env = lmdb.open(DB_PATH, subdir=subdir, readonly=True, lock=False, max_dbs=8)
        values = []
        try:
            with env.begin() as txn:
                for _, v in txn.cursor():
                    values.append(v.decode("utf-8", errors="replace"))
        finally:
            env.close()
        blob = "\n".join(values)
        bay_hits = blob.count("design_load_lbs")
        assert bay_hits >= 3, (
            f"expected >=3 occurrences of 'design_load_lbs' in LMDB values "
            f"(one per bay), found {bay_hits} — store may not be reading "
            "/app/data/bays/ into LMDB"
        )
        for bay_id in ["A", "B", "C"]:
            assert f'"{bay_id}"' in blob, (
                f"bay_id {bay_id!r} not present in any LMDB value — "
                "bay records missing from LMDB"
            )

    def test_list_reads_from_lmdb_not_json_sources(self):
        """verify list depends on LMDB; removing the db must make list fail or return empty."""
        run_cmd(["store"])
        before = run_cmd(["list"])
        assert before.returncode == 0

        backups = {}
        for suffix in ["", "-lock"]:
            p = DB_PATH + suffix
            if os.path.exists(p):
                bk = f"/tmp/joints_backup{suffix}"
                os.rename(p, bk)
                backups[p] = bk

        try:
            after = run_cmd(["list"])
            ids = [
                line.strip()
                for line in after.stdout.strip().split("\n")
                if line.strip()
            ]
            matched = [i for i in ids if i in EXPECTED_JOINT_IDS]
            assert after.returncode != 0 or len(matched) == 0, (
                f"list returned joint IDs {matched} after LMDB was moved aside — "
                "list may be reading JSON sources directly instead of LMDB"
            )
        finally:
            for original, backup in backups.items():
                if os.path.exists(backup):
                    os.rename(backup, original)
