from __future__ import annotations
import json
import shutil
import sqlite3
import subprocess
from pathlib import Path

APP = Path("/app")


def run_cli(*args, cwd=None):
    return subprocess.run(
        ["python", str(APP / "buildmatrix.py"), *map(str, args)],
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=30,
    )


def load(path):
    return json.loads(Path(path).read_text())


def copy_fixture(tmp_path):
    workspace = tmp_path / "workspace"
    shutil.copytree(APP / "workspace", workspace)
    db = tmp_path / "metadata.db"
    shutil.copy2(APP / "data/package_metadata.db", db)
    handbook = tmp_path / "handbook.md"
    shutil.copy2(APP / "data/release_handbook.md", handbook)
    out = tmp_path / "out"
    out.mkdir()
    return workspace, db, handbook, out


class TestMilestone1:
    """Inventory and handbook reconciliation behavior."""

    def test_reference_inventory_contract(self, tmp_path):
        """The reference fixture yields normalized, ordered, reconciled inventory JSON."""
        w, d, h, o = copy_fixture(tmp_path)
        r = run_cli(
            "inventory",
            "--workspace",
            w,
            "--database",
            d,
            "--handbook",
            h,
            "--output-dir",
            o,
        )
        assert r.returncode == 0, r.stderr
        raw = (o / "inventory.json").read_bytes()
        assert raw.endswith(b"\n")
        obj = json.loads(raw)
        assert list(obj) == ["schema_version", "policy_revision", "targets", "packages"]
        assert obj["policy_revision"] == "northstar-2048.03"
        assert obj["targets"] == [
            "cp311-linux_x86_64",
            "cp312-linux_x86_64",
            "cp312-macos_arm64",
        ]
        expected_packages = [
            {
                "name": "analytics-core",
                "version": "3.0.0",
                "backend": "hatchling.build",
                "requires_python": ">=3.11,<3.13",
                "source_hash": "575c62b71e47d8fb8fe3fd9e996526425c11a171fb4a9a3b70a4e2592ceca2e8",
                "project_dependencies": ["core-utils", "shared-schema"],
            },
            {
                "name": "core-utils",
                "version": "1.4.0",
                "backend": "setuptools.build_meta",
                "requires_python": ">=3.11,<3.13",
                "source_hash": "e71836951443cb6a87e28988a19340e38067d973fe1d96d9e0f1408c6f776bab",
                "project_dependencies": [],
            },
            {
                "name": "image-worker",
                "version": "2.3.0",
                "backend": "setuptools.build_meta",
                "requires_python": ">=3.11,<3.13",
                "source_hash": "8ac73ebe7a49c7fed0cc188d54d14285f01de9055ff45e5ab49cc2e9d1aac1c4",
                "project_dependencies": ["core-utils"],
            },
            {
                "name": "legacy-exporter",
                "version": "0.9.0",
                "backend": "setuptools.build_meta",
                "requires_python": ">=3.11,<3.13",
                "source_hash": "eed27c663ae344befdad623f9bb48dd8e55ff6fc3f15229d93273465758dc62f",
                "project_dependencies": ["core-utils"],
            },
            {
                "name": "report-api",
                "version": "4.2.0",
                "backend": "flit_core.buildapi",
                "requires_python": ">=3.11,<3.13",
                "source_hash": "0bc9e497a12277c1da6decc9c29083fd3ea58641437ba289e81c939b352968a9",
                "project_dependencies": ["analytics-core", "shared-schema"],
            },
            {
                "name": "shared-schema",
                "version": "2.1.0",
                "backend": "hatchling.build",
                "requires_python": ">=3.11,<3.13",
                "source_hash": "f4446ad1869aa93e81a0917d68754a7fc026013799ad40d0a1f625f063e293f5",
                "project_dependencies": [],
            },
        ]
        assert obj["packages"] == expected_packages
        assert all(
            list(package)
            == [
                "name",
                "version",
                "backend",
                "requires_python",
                "source_hash",
                "project_dependencies",
            ]
            for package in obj["packages"]
        )

    def test_normalization_collision_is_rejected_atomically(self, tmp_path):
        """A hidden-style normalized-name collision fails without replacing prior output."""
        w, d, h, o = copy_fixture(tmp_path)
        prior = o / "inventory.json"
        prior.write_text('{"kept":true}\n')
        clone = w / "Core_Utils"
        shutil.copytree(w / "core-utils", clone)
        text = (
            (clone / "pyproject.toml")
            .read_text()
            .replace('name = "core-utils"', 'name = "Core.Utils"')
        )
        (clone / "pyproject.toml").write_text(text)
        r = run_cli(
            "inventory",
            "--workspace",
            w,
            "--database",
            d,
            "--handbook",
            h,
            "--output-dir",
            o,
        )
        assert r.returncode == 2
        assert "duplicate normalized workspace package: core-utils" in r.stderr
        assert prior.read_text() == '{"kept":true}\n'

    def test_supersession_and_decoy_text(self, tmp_path):
        """Only operative blocks count and explicit supersession selects the effective revision."""
        w, d, h, o = copy_fixture(tmp_path)
        text = h.read_text()
        text += "\nRevision: fake-latest\nSupersedes: REV-2048-03\n"
        h.write_text(text)
        r = run_cli(
            "inventory",
            "--workspace",
            w,
            "--database",
            d,
            "--handbook",
            h,
            "--output-dir",
            o,
        )
        assert r.returncode == 0, r.stderr
        assert load(o / "inventory.json")["policy_revision"] == "northstar-2048.03"

    def test_database_backend_mismatch_fails(self, tmp_path):
        """The workspace backend must match its unique release metadata row."""
        w, d, h, o = copy_fixture(tmp_path)
        con = sqlite3.connect(d)
        con.execute(
            "UPDATE releases SET backend='wrong.backend' WHERE package='core-utils' AND version='1.4.0'"
        )
        con.commit()
        con.close()
        r = run_cli(
            "inventory",
            "--workspace",
            w,
            "--database",
            d,
            "--handbook",
            h,
            "--output-dir",
            o,
        )
        assert r.returncode == 2
        assert "backend mismatch for core-utils" in r.stderr

    def test_missing_release_row_is_rejected_atomically(self, tmp_path):
        """A workspace project with no matching release row fails without replacing output."""
        w, d, h, o = copy_fixture(tmp_path)
        prior = o / "inventory.json"
        prior.write_text('{"kept":true}\n')
        con = sqlite3.connect(d)
        con.execute(
            "DELETE FROM releases WHERE package='core-utils' AND version='1.4.0'"
        )
        con.commit()
        con.close()
        r = run_cli(
            "inventory",
            "--workspace",
            w,
            "--database",
            d,
            "--handbook",
            h,
            "--output-dir",
            o,
        )
        assert r.returncode == 2
        assert "expected one metadata row for core-utils==1.4.0" in r.stderr
        assert prior.read_text() == '{"kept":true}\n'

    def test_duplicate_release_rows_are_rejected_atomically(self, tmp_path):
        """Two matching release rows fail even when one row would otherwise be valid."""
        w, d, h, o = copy_fixture(tmp_path)
        prior = o / "inventory.json"
        prior.write_text('{"kept":true}\n')
        con = sqlite3.connect(d)
        con.execute("ALTER TABLE releases RENAME TO releases_original")
        con.execute(
            """CREATE TABLE releases(
                package TEXT, version TEXT, backend TEXT, requires_python TEXT,
                source_hash TEXT, yanked INTEGER NOT NULL DEFAULT 0
            )"""
        )
        con.execute("INSERT INTO releases SELECT * FROM releases_original")
        con.execute(
            "INSERT INTO releases SELECT * FROM releases_original "
            "WHERE package='core-utils' AND version='1.4.0'"
        )
        con.commit()
        con.close()
        r = run_cli(
            "inventory",
            "--workspace",
            w,
            "--database",
            d,
            "--handbook",
            h,
            "--output-dir",
            o,
        )
        assert r.returncode == 2
        assert "expected one metadata row for core-utils==1.4.0" in r.stderr
        assert prior.read_text() == '{"kept":true}\n'

    def test_malformed_operative_record_is_rejected_atomically(self, tmp_path):
        """An operative block missing required fields fails and preserves prior output."""
        w, d, h, o = copy_fixture(tmp_path)
        prior = o / "inventory.json"
        prior.write_text('{"kept":true}\n')
        with h.open("a") as handle:
            handle.write(
                "\nBEGIN OPERATIVE DECISION\n"
                "Decision-ID: BROKEN-901\n"
                "Effective: 2048-04-01\n"
                "Supersedes: NONE\n"
                "END OPERATIVE DECISION\n"
            )
        r = run_cli(
            "inventory",
            "--workspace",
            w,
            "--database",
            d,
            "--handbook",
            h,
            "--output-dir",
            o,
        )
        assert r.returncode == 2
        assert "operative decision missing required field" in r.stderr
        assert prior.read_text() == '{"kept":true}\n'

    def test_unresolved_supersession_is_rejected_atomically(self, tmp_path):
        """An operative decision cannot supersede an unknown decision ID."""
        w, d, h, o = copy_fixture(tmp_path)
        prior = o / "inventory.json"
        prior.write_text('{"kept":true}\n')
        with h.open("a") as handle:
            handle.write(
                "\nBEGIN OPERATIVE DECISION\n"
                "Decision-ID: REV-ORPHAN-901\n"
                "Effective: 2048-04-01\n"
                "Kind: policy_revision\n"
                "Revision: northstar-orphan\n"
                "Supersedes: DOES-NOT-EXIST\n"
                "END OPERATIVE DECISION\n"
            )
        r = run_cli(
            "inventory",
            "--workspace",
            w,
            "--database",
            d,
            "--handbook",
            h,
            "--output-dir",
            o,
        )
        assert r.returncode == 2
        assert "unknown superseded decision: DOES-NOT-EXIST" in r.stderr
        assert prior.read_text() == '{"kept":true}\n'
