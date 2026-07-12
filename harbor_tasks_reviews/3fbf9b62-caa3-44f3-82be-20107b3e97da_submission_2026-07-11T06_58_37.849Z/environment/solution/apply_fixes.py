#!/usr/bin/env python3
from __future__ import annotations

import shutil
from pathlib import Path

ALLOWED_PREFIXES = (
    Path("java/src"),
    Path("cpp/src"),
    Path("cpp/include"),
    Path("cpp/jni"),
    Path("cpp/CMakeLists.txt"),
)


def is_allowed(rel: Path) -> bool:
    if rel == Path("cpp/CMakeLists.txt"):
        return True
    return any(
        rel == prefix or rel.is_relative_to(prefix)
        for prefix in ALLOWED_PREFIXES
        if prefix.name != "CMakeLists.txt"
    )


def apply() -> None:
    app = Path("/app")
    fixed = Path(__file__).resolve().parent / "fixed"
    count = 0
    for src in sorted(fixed.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(fixed)
        if not is_allowed(rel):
            continue
        dst = app / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        count += 1
    print(f"Applied oracle implementation ({count} source files).")


if __name__ == "__main__":
    apply()
