from __future__ import annotations
import hashlib
from pathlib import Path
from .common import canonical_json
from .policy import policy_model
from .resolver import resolve_matrix


def _target_plan(entries, namespace, revision):
    build = {e["package"]: e for e in entries if e["status"] == "build"}
    prerequisites = {
        name: {
            d["name"]
            for d in e["dependencies"]
            if d["workspace"] and d["name"] in build
        }
        for name, e in build.items()
    }
    done = []
    cache = {}
    while len(done) < len(build):
        ready = sorted(
            name
            for name in build
            if name not in done and prerequisites[name].issubset(done)
        )
        if not ready:
            remaining = sorted(name for name in build if name not in done)
            raise ValueError("dependency cycle: " + ",".join(remaining))
        for name in ready:
            e = build[name]
            dep_ids = [cache[d] for d in sorted(prerequisites[name])]
            material = {
                "namespace": namespace,
                "policy_revision": revision,
                "target": e["target"],
                "package": name,
                "version": e["version"],
                "backend": e["backend"],
                "source_hash": e["source_hash"],
                "dependency_cache_ids": dep_ids,
            }
            cache[name] = hashlib.sha256(canonical_json(material).encode()).hexdigest()
            done.append(name)
    return [
        {
            "position": i + 1,
            "target": build[n]["target"],
            "package": n,
            "version": build[n]["version"],
            "cache_id": cache[n],
            "prerequisites": sorted(prerequisites[n]),
        }
        for i, n in enumerate(done)
    ]


def build_plan(workspace: Path, db_path: Path, handbook: Path) -> dict:
    matrix = resolve_matrix(workspace, db_path, handbook)
    policy = policy_model(handbook)
    jobs = []
    for target in matrix["targets"]:
        jobs.extend(
            _target_plan(
                [e for e in matrix["entries"] if e["target"] == target],
                policy["cache_namespace"],
                policy["revision"],
            )
        )
    blocked = [
        {"target": e["target"], "package": e["package"], "reasons": e["reasons"]}
        for e in matrix["entries"]
        if e["status"] == "blocked"
    ]
    return {
        "schema_version": 1,
        "policy_revision": policy["revision"],
        "cache_namespace": policy["cache_namespace"],
        "jobs": jobs,
        "blocked": blocked,
    }
