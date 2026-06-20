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


class TestMilestone2:
    """Cross-target compatibility and dependency resolution behavior."""

    def test_reference_matrix_applies_overrides_waivers_and_markers(self, tmp_path):
        """The matrix uses target policy rather than host state and honors exact exceptions."""
        w, d, h, o = copy_fixture(tmp_path)
        r = run_cli(
            "resolve",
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
        obj = load(o / "matrix.json")
        assert list(obj) == ["schema_version", "policy_revision", "targets", "entries"]
        assert obj["schema_version"] == 1
        assert obj["policy_revision"] == "northstar-2048.03"
        assert obj["targets"] == [
            "cp311-linux_x86_64",
            "cp312-linux_x86_64",
            "cp312-macos_arm64",
        ]
        assert len(obj["entries"]) == 18
        assert all(
            list(entry)
            == [
                "target",
                "package",
                "version",
                "backend",
                "source_hash",
                "status",
                "reasons",
                "dependencies",
            ]
            for entry in obj["entries"]
        )
        assert all(
            list(dependency) == ["name", "specifier", "selected_version", "workspace"]
            for entry in obj["entries"]
            for dependency in entry["dependencies"]
        )
        by = {(e["target"], e["package"]): e for e in obj["entries"]}
        assert by[("cp311-linux_x86_64", "image-worker")]["dependencies"] == [
            {
                "name": "core-utils",
                "specifier": ">=1.4",
                "selected_version": "1.4.0",
                "workspace": True,
            }
        ]
        deps = by[("cp312-linux_x86_64", "image-worker")]["dependencies"]
        assert [d["name"] for d in deps] == ["core-utils", "cython"]
        assert by[("cp312-linux_x86_64", "image-worker")]["status"] == "build"
        assert by[("cp311-linux_x86_64", "report-api")]["status"] == "build"
        report_macos = by[("cp312-macos_arm64", "report-api")]
        assert report_macos == {
            "target": "cp312-macos_arm64",
            "package": "report-api",
            "version": "4.2.0",
            "backend": "flit_core.buildapi",
            "source_hash": "0bc9e497a12277c1da6decc9c29083fd3ea58641437ba289e81c939b352968a9",
            "status": "build",
            "reasons": [],
            "dependencies": [
                {
                    "name": "analytics-core",
                    "specifier": ">=3",
                    "selected_version": "3.0.0",
                    "workspace": True,
                },
                {
                    "name": "shared-schema",
                    "specifier": ">=2.1",
                    "selected_version": "2.2.0",
                    "workspace": True,
                },
            ],
        }
        assert by[("cp311-linux_x86_64", "legacy-exporter")]["dependencies"] == [
            {
                "name": "core-utils",
                "specifier": ">=1.4",
                "selected_version": "1.4.0",
                "workspace": True,
            },
            {
                "name": "wheel",
                "specifier": ">=0.43",
                "selected_version": "0.43.0",
                "workspace": False,
            },
        ]
        assert by[("cp312-macos_arm64", "legacy-exporter")]["dependencies"] == [
            {
                "name": "core-utils",
                "specifier": ">=1.4",
                "selected_version": "1.4.0",
                "workspace": True,
            }
        ]
        assert all(e["status"] == "build" for e in obj["entries"])
        assert all(e["reasons"] == [] for e in obj["entries"])

    def test_yanked_highest_release_is_not_selected(self, tmp_path):
        """Dependency selection excludes a higher yanked release."""
        w, d, h, o = copy_fixture(tmp_path)
        con = sqlite3.connect(d)
        con.execute(
            "UPDATE releases SET yanked=1 WHERE package='cython' AND version='3.0.11'"
        )
        con.execute(
            "INSERT INTO releases VALUES (?,?,?,?,?,?)",
            ("cython", "3.0.10", "setuptools.build_meta", ">=3.11", "e" * 64, 0),
        )
        con.commit()
        con.close()
        r = run_cli(
            "resolve",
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
        e = next(
            x
            for x in load(o / "matrix.json")["entries"]
            if x["target"] == "cp312-linux_x86_64" and x["package"] == "image-worker"
        )
        assert (
            next(d for d in e["dependencies"] if d["name"] == "cython")[
                "selected_version"
            ]
            == "3.0.10"
        )

    def test_unwaived_failure_blocks_only_exact_target(self, tmp_path):
        """An unresolved failure blocks only its exact package, backend, version, and target."""
        w, d, h, o = copy_fixture(tmp_path)
        con = sqlite3.connect(d)
        con.execute(
            "INSERT INTO historical_failures VALUES (?,?,?,?,?,?,?,0)",
            (
                "core-utils",
                "1.4.0",
                "3.11",
                "linux_x86_64",
                "setuptools.build_meta",
                "LINKER_OOM",
                "2048-04-01T00:00:00Z",
            ),
        )
        con.commit()
        con.close()
        r = run_cli(
            "resolve",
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
        by = {
            (e["target"], e["package"]): e for e in load(o / "matrix.json")["entries"]
        }
        assert by[("cp311-linux_x86_64", "core-utils")]["reasons"] == [
            "historical_failure:LINKER_OOM"
        ]
        assert by[("cp312-linux_x86_64", "core-utils")]["status"] == "build"

    def test_unsatisfied_dependency_reason_and_atomic_output(self, tmp_path):
        """A missing compatible dependency is represented deterministically without corrupting output."""
        w, d, h, o = copy_fixture(tmp_path)
        con = sqlite3.connect(d)
        con.execute("UPDATE releases SET yanked=1 WHERE package='cython'")
        con.commit()
        con.close()
        r = run_cli(
            "resolve",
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
        e = next(
            x
            for x in load(o / "matrix.json")["entries"]
            if x["target"] == "cp312-linux_x86_64" and x["package"] == "image-worker"
        )
        assert e["status"] == "blocked"
        assert e["reasons"] == ["unsatisfied_dependency:cython"]

    def test_requires_python_is_a_standalone_reason(self, tmp_path):
        """A Python-range mismatch produces only the documented requires_python reason."""
        w, d, h, o = copy_fixture(tmp_path)
        project = w / "core-utils" / "pyproject.toml"
        project.write_text(
            project.read_text().replace(
                'requires-python = ">=3.11,<3.13"',
                'requires-python = ">=3.12,<3.13"',
            )
        )
        r = run_cli(
            "resolve",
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
        entry = next(
            item
            for item in load(o / "matrix.json")["entries"]
            if item["target"] == "cp311-linux_x86_64"
            and item["package"] == "core-utils"
        )
        assert entry["status"] == "blocked"
        assert entry["reasons"] == ["requires_python"]

    def test_backend_support_zero_is_a_standalone_reason(self, tmp_path):
        """An unsupported backend row blocks when no effective override matches."""
        w, d, h, o = copy_fixture(tmp_path)
        con = sqlite3.connect(d)
        con.execute(
            "UPDATE backend_support SET supported=0 "
            "WHERE backend='setuptools.build_meta' "
            "AND python_version='3.11' AND platform='linux_x86_64'"
        )
        con.commit()
        con.close()
        r = run_cli(
            "resolve",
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
        entry = next(
            item
            for item in load(o / "matrix.json")["entries"]
            if item["target"] == "cp311-linux_x86_64"
            and item["package"] == "core-utils"
        )
        assert entry["status"] == "blocked"
        assert entry["reasons"] == ["backend_unsupported"]

    def test_backend_override_deny_flips_supported_row(self, tmp_path):
        """A matching deny override wins over backend_support supported=1."""
        w, d, h, o = copy_fixture(tmp_path)
        with h.open("a") as handle:
            handle.write(
                "\nBEGIN OPERATIVE DECISION\n"
                "Decision-ID: BE-DENY-901\n"
                "Effective: 2048-04-01\n"
                "Kind: backend_override\n"
                "Backend: setuptools.build_meta\n"
                "Python: 3.11\n"
                "Platform: linux_x86_64\n"
                "Action: deny\n"
                "Reason: isolated_denial_test\n"
                "Supersedes: NONE\n"
                "END OPERATIVE DECISION\n"
            )
        r = run_cli(
            "resolve",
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
        entries = load(o / "matrix.json")["entries"]
        core = next(
            entry
            for entry in entries
            if entry["target"] == "cp311-linux_x86_64"
            and entry["package"] == "core-utils"
        )
        assert core["status"] == "blocked"
        assert core["reasons"] == ["backend_unsupported"]
