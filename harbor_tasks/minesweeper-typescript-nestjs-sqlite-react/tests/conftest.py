"""Re-export shared fixtures and capture per-test outcomes for the milestone ledger."""

from __future__ import annotations

import pytest

from common_minesweeper import result_row, server, ui_server  # noqa: F401


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """After each test 'call' phase, append a result row to the test module's ROWS list."""
    outcome = yield
    report = outcome.get_result()
    if report.when != "call":
        return
    rows = getattr(item.module, "ROWS", None)
    if rows is None:
        return
    docstring = (item.function.__doc__ or "").strip().split("\n")[0]
    case = item.name
    if "[" in case:
        case = case.split("[", 1)[1].rstrip("]")
    rows.append(
        result_row(
            phase=item.cls.__name__ if item.cls else "module",
            case=case,
            result=report.outcome,
            detail=docstring or "-",
        )
    )
