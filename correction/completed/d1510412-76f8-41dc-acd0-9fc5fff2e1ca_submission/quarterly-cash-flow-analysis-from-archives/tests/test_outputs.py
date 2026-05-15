import csv
import io
import re
import subprocess
from pathlib import Path
from zipfile import ZipFile

import pytest


DATA_DIR = Path("/app/data")
ARCHIVE_PATH = DATA_DIR / "TSLA_Financials.zip"
MODULE_PATH = Path("/app/cash_flow_metrics.py")
RESULT_PATH = Path("/app/results.txt")
EXPECTED_MEMBERS = {
    "TSLA_Q3_2025_BS.csv",
    "TSLA_Q3_2025_CF.csv",
    "TSLA_Q3_2025_PL.csv",
}


def _parse_amount(value: str) -> float:
    text = str(value).strip().replace("$", "").replace(",", "")
    if text in {"", "-", "—"}:
        raise AssertionError(f"Cannot parse blank financial value: {value!r}")
    is_negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    amount = float(re.sub(r"[^0-9.-]", "", text))
    return -amount if is_negative else amount


def _rows_from_archive(member_name: str) -> list[dict[str, str]]:
    with ZipFile(ARCHIVE_PATH) as archive:
        with archive.open(member_name) as member:
            text = io.TextIOWrapper(member, encoding="utf-8", newline="")
            return list(csv.DictReader(text))


def _find_value(rows: list[dict[str, str]], label_pattern: str, column_hint: str) -> float:
    pattern = re.compile(label_pattern, re.IGNORECASE)
    for row in rows:
        if pattern.search(row["Line Item"]):
            for column, value in row.items():
                if column != "Line Item" and column_hint.lower() in column.lower():
                    return _parse_amount(value)
    raise AssertionError(f"Could not find {label_pattern!r} for {column_hint!r}")


def _expected_metrics() -> list[float]:
    cf_rows = _rows_from_archive("TSLA_Q3_2025_CF.csv")
    pl_rows = _rows_from_archive("TSLA_Q3_2025_PL.csv")

    operating_cash_flow = _find_value(
        cf_rows,
        r"Net cash provided by operating activities",
        "2025",
    )
    total_revenue = _find_value(pl_rows, r"Total revenues", "9 months ending 2025")
    capex = abs(
        _find_value(
            cf_rows,
            r"Purchases of property and equipment excluding finance leases",
            "2025",
        )
    )
    debt_service = _find_value(cf_rows, r"Total Debt Service", "2025")

    return [
        round((operating_cash_flow / total_revenue) * 100, 3),
        round(capex / operating_cash_flow, 3),
        round((capex / operating_cash_flow) * 100, 3),
        round(operating_cash_flow / debt_service, 3),
    ]


def _run_module_from_archive() -> list[str]:
    for csv_path in DATA_DIR.glob("TSLA_Q3_2025_*.csv"):
        csv_path.unlink()
    RESULT_PATH.unlink(missing_ok=True)

    result = subprocess.run(
        ["python3", str(MODULE_PATH)],
        cwd="/app",
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        "cash_flow_metrics.py should run successfully as a script.\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )
    assert RESULT_PATH.exists(), "Running the module should create /app/results.txt"
    return [line.strip() for line in RESULT_PATH.read_text().splitlines() if line.strip()]


def test_archive_contains_required_financial_statements():
    """The data archive should contain the three required Tesla Q3 2025 CSV statements."""
    assert ARCHIVE_PATH.exists(), "TSLA_Financials.zip missing from /app/data"
    with ZipFile(ARCHIVE_PATH) as archive:
        assert set(archive.namelist()) == EXPECTED_MEMBERS


def test_module_exists_at_required_path():
    """The cash flow metrics module should exist at the importable path required by the task."""
    assert MODULE_PATH.exists(), "cash_flow_metrics.py missing"


def test_script_extracts_archive_and_writes_three_metrics():
    """The module should extract the ZIP archive and write three result lines."""
    lines = _run_module_from_archive()
    assert len(lines) == 3, f"Expected 3 lines, got {len(lines)}"
    for member_name in EXPECTED_MEMBERS:
        assert (DATA_DIR / member_name).exists(), f"{member_name} was not extracted"


def test_result_values_are_numeric_with_three_decimal_places():
    """Each output metric should be numeric and formatted to exactly three decimal places."""
    lines = _run_module_from_archive()
    for index, line in enumerate(lines, 1):
        assert re.fullmatch(r"-?\d+\.\d{3}", line), (
            f"Line {index} should be a number with exactly three decimals, got {line!r}"
        )


def test_expected_metric_values_derive_from_archive_data():
    """The reported metrics should match the formulas applied to the archived financial data."""
    actual = [float(line) for line in _run_module_from_archive()]
    expected = _expected_metrics()
    assert actual[0] == pytest.approx(expected[0], abs=0.0005)
    assert actual[1] == pytest.approx(expected[1], abs=0.0005) or actual[1] == pytest.approx(
        expected[2],
        abs=0.0005,
    )
    assert actual[2] == pytest.approx(expected[3], abs=0.0005)
