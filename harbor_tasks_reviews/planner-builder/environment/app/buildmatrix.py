#!/usr/bin/env python3
from __future__ import annotations
import argparse
import sys
from pathlib import Path
from matrixlib.common import atomic_write_json
from matrixlib.inventory import load_inventory
from matrixlib.resolver import resolve_matrix
from matrixlib.planner import build_plan


def parser():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["inventory", "resolve", "plan"])
    p.add_argument("--workspace", type=Path, default=Path("/app/workspace"))
    p.add_argument(
        "--database", type=Path, default=Path("/app/data/package_metadata.db")
    )
    p.add_argument(
        "--handbook", type=Path, default=Path("/app/data/release_handbook.md")
    )
    p.add_argument("--output-dir", type=Path, default=Path("/app/output"))
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        if a.command == "inventory":
            obj = load_inventory(a.workspace, a.database, a.handbook)
            out = a.output_dir / "inventory.json"
        elif a.command == "resolve":
            obj = resolve_matrix(a.workspace, a.database, a.handbook)
            out = a.output_dir / "matrix.json"
        else:
            obj = build_plan(a.workspace, a.database, a.handbook)
            out = a.output_dir / "artifact-plan.json"
        atomic_write_json(out, obj)
        print(out)
        return 0
    except (ValueError, KeyError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
