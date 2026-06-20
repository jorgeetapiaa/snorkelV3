from __future__ import annotations
import sqlite3
from pathlib import Path
from packaging.markers import Marker
from packaging.specifiers import SpecifierSet
from .common import normalize_name
from .inventory import load_inventory
from .policy import policy_model


def split_target(target: str):
    py_tag, platform = target.split("-", 1)
    return py_tag[2] + "." + py_tag[3:], platform


def marker_applies(
    marker: str, python_version: str, platform: str, policy: dict
) -> bool:
    if not marker:
        return True
    # uses the executing host rather than the requested target
    return Marker(marker).evaluate()
    env = {
        "python_version": python_version,
        "python_full_version": python_version + ".0",
        "implementation_name": "cpython",
        "platform_python_implementation": "CPython",
        "os_name": "posix",
        "sys_platform": "linux" if platform.startswith("linux") else "darwin",
        "platform_system": policy["marker_environment"][platform]["platform_system"],
        "platform_machine": policy["marker_environment"][platform]["platform_machine"],
    }
    return Marker(marker).evaluate(env)


def resolve_matrix(workspace: Path, db_path: Path, handbook: Path) -> dict:
    inventory = load_inventory(workspace, db_path, handbook)
    policy = policy_model(handbook)
    package_map = {p["name"]: p for p in inventory["packages"]}
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    entries = []
    try:
        for target in policy["targets"]:
            py, platform = split_target(target)
            for name in sorted(package_map):
                pkg = package_map[name]
                reasons = []
                if py not in SpecifierSet(pkg["requires_python"]):
                    reasons.append("requires_python")
                row = con.execute(
                    "SELECT supported FROM backend_support WHERE backend=? AND python_version=? AND platform=?",
                    (pkg["backend"], py, platform),
                ).fetchone()
                supported = bool(row and row["supported"])
                override = next(
                    (
                        o
                        for o in policy["backend_overrides"]
                        if (o["backend"], o["python"], o["platform"])
                        == (pkg["backend"], py, platform)
                    ),
                    None,
                )
                if override and override["action"] == "deny":
                    supported = False
                if not supported:
                    reasons.append("backend_unsupported")
                failures = con.execute(
                    "SELECT failure_code FROM historical_failures WHERE package=? AND version=? AND python_version=? AND platform=? AND backend=? AND resolved=0 ORDER BY failure_code",
                    (name, pkg["version"], py, platform, pkg["backend"]),
                ).fetchall()
                for failure in failures:
                    waived = any(
                        (
                            w["package"],
                            w["version"],
                            w["python"],
                            w["platform"],
                            w["failure_code"],
                            w["action"],
                        )
                        == (
                            name,
                            pkg["version"],
                            py,
                            platform,
                            failure["failure_code"],
                            "waive",
                        )
                        for w in policy["failure_waivers"]
                    )
                    if not waived:
                        reasons.append("historical_failure:" + failure["failure_code"])
                dep_rows = con.execute(
                    "SELECT dependency,specifier,marker FROM build_dependencies WHERE package=? AND version=? ORDER BY dependency,specifier,marker",
                    (name, pkg["version"]),
                ).fetchall()
                deps = []
                for dep in dep_rows:
                    if marker_applies(dep["marker"], py, platform, policy):
                        dep_name = normalize_name(dep["dependency"])
                        rel = con.execute(
                            "SELECT version,yanked FROM releases WHERE package=? ORDER BY version DESC",
                            (dep_name,),
                        ).fetchall()
                        candidates = [
                            r["version"]
                            for r in rel
                            if (
                                not dep["specifier"]
                                or r["version"] in SpecifierSet(dep["specifier"])
                            )
                        ]
                        if not candidates:
                            reasons.append("unsatisfied_dependency:" + dep_name)
                        deps.append(
                            {
                                "name": dep_name,
                                "specifier": dep["specifier"],
                                "selected_version": candidates[0]
                                if candidates
                                else None,
                                "workspace": dep_name in package_map,
                            }
                        )
                entries.append(
                    {
                        "target": target,
                        "package": name,
                        "version": pkg["version"],
                        "backend": pkg["backend"],
                        "source_hash": pkg["source_hash"],
                        "status": "blocked" if reasons else "build",
                        "reasons": sorted(set(reasons)),
                        "dependencies": deps,
                    }
                )
    finally:
        con.close()
    return {
        "schema_version": 1,
        "policy_revision": policy["revision"],
        "targets": policy["targets"],
        "entries": entries,
    }
