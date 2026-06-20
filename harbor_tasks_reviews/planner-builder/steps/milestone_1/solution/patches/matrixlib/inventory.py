from __future__ import annotations
import sqlite3
import tomllib
from pathlib import Path
from .common import normalize_name
from .policy import policy_model


def load_inventory(workspace: Path, db_path: Path, handbook: Path) -> dict:
    policy = policy_model(handbook)
    packages = []
    seen = {}
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        for pyproject in sorted(
            workspace.glob("*/pyproject.toml"),
            key=lambda p: normalize_name(p.parent.name),
        ):
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
            project = data["project"]
            build = data["build-system"]
            name = normalize_name(str(project["name"]))
            version = str(project["version"])
            backend = str(build["build-backend"])
            if name in seen:
                raise ValueError(f"duplicate normalized workspace package: {name}")
            seen[name] = pyproject
            rows = con.execute(
                "SELECT version,backend,requires_python,source_hash,yanked FROM releases WHERE package=? AND version=? ORDER BY version,backend,source_hash",
                (name, version),
            ).fetchall()
            if len(rows) != 1:
                raise ValueError(f"expected one metadata row for {name}=={version}")
            row = rows[0]
            if row["backend"] != backend:
                raise ValueError(f"backend mismatch for {name}")
            deps = sorted(
                {
                    normalize_name(
                        str(x)
                        .split(";", 1)[0]
                        .split("[", 1)[0]
                        .split("<", 1)[0]
                        .split(">", 1)[0]
                        .split("=", 1)[0]
                        .split("!", 1)[0]
                        .split("~", 1)[0]
                        .strip()
                    )
                    for x in project.get("dependencies", [])
                }
            )
            packages.append(
                {
                    "name": name,
                    "version": version,
                    "backend": backend,
                    "requires_python": str(project.get("requires-python", "")),
                    "source_hash": row["source_hash"],
                    "project_dependencies": deps,
                }
            )
    finally:
        con.close()
    return {
        "schema_version": 1,
        "policy_revision": policy["revision"],
        "targets": policy["targets"],
        "packages": packages,
    }
