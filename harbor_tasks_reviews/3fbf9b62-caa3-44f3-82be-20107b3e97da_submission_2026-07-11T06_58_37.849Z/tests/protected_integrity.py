from __future__ import annotations

import hashlib
from pathlib import Path

APP_ROOT = Path("/app")

FIXTURES_TREE_SHA256 = (
    "50b3b087476c01a06917058e7e1a7ecddf3128736a35bf9a8df4e6cdb7141be8"
)
RUN_INTEGRATION_TESTS_SHA256 = (
    "cb514207e98a198c75363454dacc8d43f743a21ffcfd413837b8acb43dda934a"
)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_sha256(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix().encode("utf-8")
        digest.update(rel)
        digest.update(path.read_bytes())
    return digest.hexdigest()


def assert_protected_integrity() -> None:
    fixtures_root = APP_ROOT / "fixtures"
    integration = APP_ROOT / "scripts/run_integration_tests.sh"

    assert fixtures_root.is_dir(), "missing /app/fixtures"
    assert integration.is_file(), "missing /app/scripts/run_integration_tests.sh"

    got_fixtures = tree_sha256(fixtures_root)
    assert got_fixtures == FIXTURES_TREE_SHA256, (
        "protected fixtures tree was modified "
        f"(expected {FIXTURES_TREE_SHA256}, got {got_fixtures})"
    )

    got_integration = file_sha256(integration)
    assert got_integration == RUN_INTEGRATION_TESTS_SHA256, (
        "protected run_integration_tests.sh was modified "
        f"(expected {RUN_INTEGRATION_TESTS_SHA256}, got {got_integration})"
    )
