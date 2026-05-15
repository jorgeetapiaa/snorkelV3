from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest


REPORT_PATH = Path("/app/output/dependency_report.json")
AUDITOR_PATH = Path("/app/auditor.py")

EXPECTED_DECLARED_PYTHON = [
    "Django",
    "celery",
    "flask",
    "lodash",
    "numpy",
    "pytest",
    "redis-py",
    "requests",
    "unpinned-lib",
]
EXPECTED_DECLARED_NODE = ["@scope/charts", "axios", "express", "jest", "leftpad", "lodash"]
EXPECTED_UNUSED_PYTHON = ["lodash", "numpy"]
EXPECTED_UNUSED_NODE = ["axios", "express", "jest", "leftpad"]
EXPECTED_MISSING_PYTHON = ["nonexistent_python_pkg"]
EXPECTED_MISSING_NODE = ["dayjs", "react"]
EXPECTED_UNPINNED_PYTHON = ["flask", "numpy", "pytest", "redis-py", "requests", "unpinned-lib"]
EXPECTED_SECURITY_PYTHON = ["flask", "redis-py"]
EXPECTED_SECURITY_NODE = ["leftpad", "lodash"]
EXPECTED_CONFLICTS = [
    {
        "package": "lodash",
        "python_version": "==1.0.0",
        "node_version": "4.17.21",
    }
]


@pytest.fixture(scope="module")
def report_output() -> dict:
    """Load the generated dependency report."""
    if not REPORT_PATH.exists():
        pytest.fail(f"Report file {REPORT_PATH} does not exist")
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def assert_sorted_unique(values: list[str], field_name: str) -> None:
    assert values == sorted(values), f"{field_name} must be sorted case-sensitively"
    assert len(values) == len(set(values)), f"{field_name} must not contain duplicates"


def test_output_file_exists_and_is_valid_json(report_output):
    """The CLI should create dependency_report.json containing valid JSON."""
    assert REPORT_PATH.exists(), f"Output file {REPORT_PATH} does not exist"
    assert isinstance(report_output, dict)


def test_report_structure(report_output):
    """The report should have exactly the required top-level and nested schema."""
    assert set(report_output) == {
        "declared_deps",
        "unused_deps",
        "missing_deps",
        "unpinned_python_packages",
        "cross_ecosystem_conflicts",
        "security_warnings",
        "project_health_score",
    }

    for parent in ["declared_deps", "unused_deps", "missing_deps", "security_warnings"]:
        assert set(report_output[parent]) == {"python", "node"}
        assert isinstance(report_output[parent]["python"], list)
        assert isinstance(report_output[parent]["node"], list)

    assert isinstance(report_output["unpinned_python_packages"], list)
    assert isinstance(report_output["cross_ecosystem_conflicts"], list)
    assert isinstance(report_output["project_health_score"], int)


def test_declared_dependencies(report_output):
    """Declared dependencies should reflect requirements and package-lock precedence exactly."""
    assert report_output["declared_deps"]["python"] == EXPECTED_DECLARED_PYTHON
    assert report_output["declared_deps"]["node"] == EXPECTED_DECLARED_NODE

    assert "Django" in report_output["declared_deps"]["python"]
    assert "django" not in report_output["declared_deps"]["python"], "Python package case must be preserved"
    assert all("[" not in pkg and "]" not in pkg for pkg in report_output["declared_deps"]["python"])


def test_package_lock_replaces_package_json(report_output):
    """package-lock.json should replace package.json rather than merge with it."""
    declared_node = set(report_output["declared_deps"]["node"])

    assert {"@scope/charts", "axios", "express", "jest", "leftpad", "lodash"}.issubset(declared_node)
    assert "react" not in declared_node
    assert "moment" not in declared_node
    assert "typescript" not in declared_node
    assert "eslint" not in declared_node


def test_unused_dependencies(report_output):
    """Unused dependencies should include declared packages that are not imported."""
    assert report_output["unused_deps"]["python"] == EXPECTED_UNUSED_PYTHON
    assert report_output["unused_deps"]["node"] == EXPECTED_UNUSED_NODE

    assert "redis-py" not in report_output["unused_deps"]["python"], "redis-py maps to the redis import"
    assert "unpinned-lib" not in report_output["unused_deps"]["python"], "hyphenated packages map to underscore imports"
    assert "@scope/charts" not in report_output["unused_deps"]["node"], "scoped dynamic import should mark the package used"
    assert "lodash" not in report_output["unused_deps"]["node"], "tsx import should mark lodash used"


def test_missing_dependencies(report_output):
    """Missing dependencies should include undeclared external imports and exclude local or mapped imports."""
    assert report_output["missing_deps"]["python"] == EXPECTED_MISSING_PYTHON
    assert report_output["missing_deps"]["node"] == EXPECTED_MISSING_NODE

    assert "api" not in report_output["missing_deps"]["python"], "nested local api package should not be missing"
    assert "redis" not in report_output["missing_deps"]["python"], "redis import is provided by redis-py"
    assert "unpinned_lib" not in report_output["missing_deps"]["python"], "unpinned-lib provides unpinned_lib"
    assert "@scope/charts" not in report_output["missing_deps"]["node"], "declared scoped packages should not be missing"


def test_unpinned_python_packages(report_output):
    """Only packages without exact ==X.Y.Z pins after constraints are unpinned."""
    assert report_output["unpinned_python_packages"] == EXPECTED_UNPINNED_PYTHON

    assert "Django" not in report_output["unpinned_python_packages"], "constraints pin Django to ==4.2.7"
    assert "celery" not in report_output["unpinned_python_packages"], "constraints pin celery to ==5.3.6"
    assert "lodash" not in report_output["unpinned_python_packages"], "lodash has an exact ==1.0.0 pin"
    assert "requests" in report_output["unpinned_python_packages"], "constraints leave requests as <2.29"


def test_security_warnings(report_output):
    """Security warnings should flag unsafe packages that are also declared dependencies."""
    assert report_output["security_warnings"]["python"] == EXPECTED_SECURITY_PYTHON
    assert report_output["security_warnings"]["node"] == EXPECTED_SECURITY_NODE

    assert "oldpkg" not in report_output["security_warnings"]["python"]
    assert "unmaintained-js" not in report_output["security_warnings"]["node"]


def test_cross_ecosystem_conflicts(report_output):
    """Cross-ecosystem conflicts should require the same package and major-version delta >= 2."""
    assert report_output["cross_ecosystem_conflicts"] == EXPECTED_CONFLICTS

    for conflict in report_output["cross_ecosystem_conflicts"]:
        assert set(conflict) == {"package", "python_version", "node_version"}
        assert all(isinstance(value, str) for value in conflict.values())


def test_project_health_score(report_output):
    """The health score should use the exact weighted penalty formula and clamp to zero."""
    num_unused = len(EXPECTED_UNUSED_PYTHON) + len(EXPECTED_UNUSED_NODE)
    num_missing = len(EXPECTED_MISSING_PYTHON) + len(EXPECTED_MISSING_NODE)
    num_unpinned = len(EXPECTED_UNPINNED_PYTHON)
    num_unsafe = len(EXPECTED_SECURITY_PYTHON) + len(EXPECTED_SECURITY_NODE)
    num_conflicts = len(EXPECTED_CONFLICTS)
    expected_score = max(
        0,
        100
        - (8 * num_unused)
        - (15 * num_missing)
        - (5 * num_unpinned)
        - (20 * num_unsafe)
        - (10 * num_conflicts),
    )

    assert expected_score == 0
    assert report_output["project_health_score"] == expected_score


def test_lists_are_sorted_and_unique(report_output):
    """All string arrays should be sorted case-sensitively and deduplicated."""
    arrays_to_check = {
        "declared_deps.python": report_output["declared_deps"]["python"],
        "declared_deps.node": report_output["declared_deps"]["node"],
        "unused_deps.python": report_output["unused_deps"]["python"],
        "unused_deps.node": report_output["unused_deps"]["node"],
        "missing_deps.python": report_output["missing_deps"]["python"],
        "missing_deps.node": report_output["missing_deps"]["node"],
        "unpinned_python_packages": report_output["unpinned_python_packages"],
        "security_warnings.python": report_output["security_warnings"]["python"],
        "security_warnings.node": report_output["security_warnings"]["node"],
    }

    for field_name, values in arrays_to_check.items():
        assert_sorted_unique(values, field_name)

    conflicts = [tuple(sorted(conflict.items())) for conflict in report_output["cross_ecosystem_conflicts"]]
    assert len(conflicts) == len(set(conflicts)), "cross_ecosystem_conflicts must not contain duplicates"


def test_cli_can_be_invoked_again(report_output):
    """python3 /app/auditor.py should be rerunnable and regenerate the same report."""
    assert AUDITOR_PATH.exists(), "auditor.py must exist"

    result = subprocess.run(
        ["python3", str(AUDITOR_PATH)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr

    regenerated = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    assert regenerated == report_output
