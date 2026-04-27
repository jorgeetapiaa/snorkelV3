"""Tests for milestone 2 (transform/filter/aggregate)."""

from __future__ import annotations

import subprocess
from pathlib import Path


def _etl_script() -> Path:
    candidate = Path("/app/etl_tool.sh")
    if candidate.exists():
        return candidate
    return Path(__file__).resolve().parents[1] / "environment" / "app" / "etl_tool.sh"


def _write_input_csv(path: Path) -> None:
    path.write_text("Ava,120.0\nBen,70.0\nAva,80.0\nCara,300.0\n", encoding="utf-8")


class TestMilestone2:
    def test_transform_filters_below_threshold(self, tmp_path: Path) -> None:
        """Rows below min-amount are dropped; survivors are grouped with two-decimal totals and counts."""
        input_csv = tmp_path / "extract.csv"
        output_csv = tmp_path / "transformed.csv"
        _write_input_csv(input_csv)
        script = _etl_script()

        result = subprocess.run(
            [
                "bash",
                str(script),
                "transform",
                "--input",
                str(input_csv),
                "--output",
                str(output_csv),
                "--min-amount",
                "100",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        assert output_csv.read_text().strip().splitlines() == ["Ava,120.00,1", "Cara,300.00,1"]

    def test_transform_aggregates_totals_and_counts(self, tmp_path: Path) -> None:
        """Per-customer sum and transaction count are correct when multiple rows survive the filter."""
        input_csv = tmp_path / "extract.csv"
        output_csv = tmp_path / "transformed.csv"
        _write_input_csv(input_csv)
        script = _etl_script()

        result = subprocess.run(
            [
                "bash",
                str(script),
                "transform",
                "--input",
                str(input_csv),
                "--output",
                str(output_csv),
                "--min-amount",
                "50",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        assert output_csv.read_text().strip().splitlines() == [
            "Ava,200.00,2",
            "Ben,70.00,1",
            "Cara,300.00,1",
        ]

    def test_transform_boundary_at_threshold(self, tmp_path: Path) -> None:
        """A row at exactly min-amount survives; strictly below does not."""
        input_csv = tmp_path / "boundary.csv"
        output_csv = tmp_path / "out.csv"
        input_csv.write_text("Ava,100.0\nBen,99.99\n", encoding="utf-8")
        script = _etl_script()

        result = subprocess.run(
            [
                "bash",
                str(script),
                "transform",
                "--input",
                str(input_csv),
                "--output",
                str(output_csv),
                "--min-amount",
                "100",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        assert output_csv.read_text().strip().splitlines() == ["Ava,100.00,1"]
