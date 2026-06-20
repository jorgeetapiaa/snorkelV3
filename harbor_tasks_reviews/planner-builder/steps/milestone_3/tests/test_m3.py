from __future__ import annotations
import hashlib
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


class TestMilestone3:
    """Topological planning, canonical cache IDs, and atomic reproducibility."""

    def test_reference_plan_is_dependency_ordered_and_reproducible(self, tmp_path):
        """Repeated plans are byte-identical and every prerequisite precedes its consumer."""
        w, d, h, o = copy_fixture(tmp_path)
        stale = o / "unrelated.json"
        stale.write_text("keep\n")
        r = run_cli(
            "plan",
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
        first = (o / "artifact-plan.json").read_bytes()
        r = run_cli(
            "plan",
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
        assert first == (o / "artifact-plan.json").read_bytes()
        assert stale.read_text() == "keep\n"
        assert not list(o.glob("*.tmp"))
        obj = json.loads(first)
        assert list(obj) == [
            "schema_version",
            "policy_revision",
            "cache_namespace",
            "jobs",
            "blocked",
        ]
        assert obj["cache_namespace"] == "pep517-northstar-v3"
        assert obj["blocked"] == []
        for target in obj["jobs"]:
            assert list(target) == [
                "position",
                "target",
                "package",
                "version",
                "cache_id",
                "prerequisites",
            ]
        grouped = {}
        for job in obj["jobs"]:
            grouped.setdefault(job["target"], []).append(job)
        expected_packages = [
            "core-utils",
            "shared-schema",
            "analytics-core",
            "image-worker",
            "legacy-exporter",
            "report-api",
        ]
        expected_prerequisites = {
            "core-utils": [],
            "shared-schema": [],
            "analytics-core": ["core-utils", "shared-schema"],
            "image-worker": ["core-utils"],
            "legacy-exporter": ["core-utils"],
            "report-api": ["analytics-core", "shared-schema"],
        }
        assert list(grouped) == [
            "cp311-linux_x86_64",
            "cp312-linux_x86_64",
            "cp312-macos_arm64",
        ]
        for target, jobs in grouped.items():
            assert [job["target"] for job in jobs] == [target] * 6
            assert [job["package"] for job in jobs] == expected_packages
            assert [job["position"] for job in jobs] == list(range(1, 7))
            assert {
                job["package"]: job["prerequisites"] for job in jobs
            } == expected_prerequisites
            assert {job["package"]: job["version"] for job in jobs} == {
                "core-utils": "1.4.0",
                "shared-schema": "2.1.0",
                "analytics-core": "3.0.0",
                "image-worker": "2.3.0",
                "legacy-exporter": "0.9.0",
                "report-api": "4.2.0",
            }
            positions = {job["package"]: job["position"] for job in jobs}
            assert all(
                positions[prerequisite] < job["position"]
                for job in jobs
                for prerequisite in job["prerequisites"]
            )
            assert all(len(job["cache_id"]) == 64 for job in jobs)
            assert all(set(job["cache_id"]) <= set("0123456789abcdef") for job in jobs)

    def test_cache_id_matches_independent_canonical_recomputation(self, tmp_path):
        """Cache IDs include the required canonical fields and dependency cache IDs."""
        w, d, h, o = copy_fixture(tmp_path)
        assert (
            run_cli(
                "plan",
                "--workspace",
                w,
                "--database",
                d,
                "--handbook",
                h,
                "--output-dir",
                o,
            ).returncode
            == 0
        )
        obj = load(o / "artifact-plan.json")
        jobs = {(j["target"], j["package"]): j for j in obj["jobs"]}
        target = "cp311-linux_x86_64"
        j = jobs[(target, "analytics-core")]
        deps = [jobs[(target, n)]["cache_id"] for n in sorted(j["prerequisites"])]
        material = {
            "namespace": "pep517-northstar-v3",
            "policy_revision": "northstar-2048.03",
            "target": target,
            "package": "analytics-core",
            "version": "3.0.0",
            "backend": "hatchling.build",
            "source_hash": next(
                e["source_hash"]
                for e in load_after_resolve(w, d, h, o)
                if e["target"] == target and e["package"] == "analytics-core"
            ),
            "dependency_cache_ids": deps,
        }
        expected = hashlib.sha256(
            json.dumps(
                material, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode()
        ).hexdigest()
        assert j["cache_id"] == expected

    def test_cycle_failure_preserves_previous_plan(self, tmp_path):
        """A target-local cycle reports sorted remaining names and preserves the valid plan."""
        w, d, h, o = copy_fixture(tmp_path)
        assert (
            run_cli(
                "plan",
                "--workspace",
                w,
                "--database",
                d,
                "--handbook",
                h,
                "--output-dir",
                o,
            ).returncode
            == 0
        )
        prior = (o / "artifact-plan.json").read_bytes()
        con = sqlite3.connect(d)
        con.execute(
            "INSERT INTO build_dependencies VALUES (?,?,?,?,?)",
            (
                "core-utils",
                "1.4.0",
                "analytics-core",
                ">=3.0",
                "python_version == '3.11'",
            ),
        )
        con.commit()
        con.close()
        r = run_cli(
            "plan",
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
        assert (
            "error: dependency cycle: analytics-core,core-utils,image-worker,legacy-exporter,report-api"
            in r.stderr
        )
        assert (o / "artifact-plan.json").read_bytes() == prior

    def test_blocked_entries_are_not_jobs(self, tmp_path):
        """Blocked matrix entries appear only in blocked and do not create plan edges."""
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
            "plan",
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
        obj = load(o / "artifact-plan.json")
        blocked = {
            "target": "cp311-linux_x86_64",
            "package": "core-utils",
            "reasons": ["historical_failure:LINKER_OOM"],
        }
        assert blocked in obj["blocked"]
        assert list(next(item for item in obj["blocked"] if item == blocked)) == [
            "target",
            "package",
            "reasons",
        ]
        assert not any(
            j["target"] == "cp311-linux_x86_64" and j["package"] == "core-utils"
            for j in obj["jobs"]
        )
        linux_jobs = {
            job["package"]: job
            for job in obj["jobs"]
            if job["target"] == "cp311-linux_x86_64"
        }
        assert linux_jobs["shared-schema"]["prerequisites"] == []
        assert linux_jobs["analytics-core"]["prerequisites"] == ["shared-schema"]
        assert linux_jobs["image-worker"]["prerequisites"] == []
        assert linux_jobs["legacy-exporter"]["prerequisites"] == []
        assert linux_jobs["report-api"]["prerequisites"] == [
            "analytics-core",
            "shared-schema",
        ]
        assert all(
            "core-utils" not in job["prerequisites"] for job in linux_jobs.values()
        )


def load_after_resolve(w, d, h, o):
    r = run_cli(
        "resolve", "--workspace", w, "--database", d, "--handbook", h, "--output-dir", o
    )
    assert r.returncode == 0, r.stderr
    return load(o / "matrix.json")["entries"]
