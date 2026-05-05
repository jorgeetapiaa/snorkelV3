import csv
import json
import shutil
import sqlite3
import subprocess
import time
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen


WORKSPACE = Path("/app/workspace")
DATA_DIR = WORKSPACE / "data"
REPORT_DIR = WORKSPACE / "reports"
ENTRYPOINT = WORKSPACE / "src" / "sales_report.jl"
DB_PATH = DATA_DIR / "sales.db"
API_LOG = Path("/tmp/tax_api_calls.jsonl")
ALT_API_LOG = Path("/tmp/tax_api_alt_calls.jsonl")


def wait_for_api(url, timeout=20):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.2)
    raise AssertionError(f"API did not become ready at {url}")


def decimal_value(value):
    return Decimal(str(value)).quantize(Decimal("0.01"))


def read_api_log():
    return [json.loads(line) for line in API_LOG.read_text().splitlines() if line.strip()]


def run_sales_tool(input_path, db_path, api_base, report_dir):
    return subprocess.run(
        [
            "julia",
            str(ENTRYPOINT),
            "--input",
            str(input_path),
            "--db",
            str(db_path),
            "--api-base",
            api_base,
            "--out-dir",
            str(report_dir),
        ],
        text=True,
        capture_output=True,
        timeout=300,
    )


class TestJuliaSalesReport:
    @classmethod
    def setup_class(cls):
        shutil.rmtree(DATA_DIR, ignore_errors=True)
        shutil.rmtree(REPORT_DIR, ignore_errors=True)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        API_LOG.unlink(missing_ok=True)

        (DATA_DIR / "sales.csv").write_text(
            "\n".join(
                [
                    "order_id,order_date,region,product,quantity,unit_price,discount_pct",
                    "A100,2025-01-05,West,Widget,2,50.00,10",
                    "A101,2025-01-09,East,Gadget,3,20.00,0",
                    ",2025-01-20,East,Gadget,1,10.00,0",
                    "A102,2025-02-01,West,Widget,1,100.00,25",
                    "A103,2025-02-30,North,Widget,1,10.00,0",
                    "A104,2025-02-02,,Widget,1,10.00,0",
                    "A105,2025-02-03,East,,1,10.00,0",
                    "A106,2025-02-04,East,Gadget,0,10.00,0",
                    "A107,2025-02-05,East,Gadget,2,abc,0",
                    "A108,2025-02-06,East,Gadget,2,10.00,120",
                    "A101,2025-02-07,South,Gadget,1,10.00,0",
                    "A109,2025-02-08,South,Bundle,4,12.50,20",
                    "A110,2025-03-10,Central,Widget,5,10.00,5",
                    "A111,2025-01-18,West,Accessory,1,20.00,0",
                    "X999,2025-01-01,,Widget,0,10.00,0",
                ]
            )
            + "\n"
        )

        stale_conn = sqlite3.connect(DB_PATH)
        stale_conn.execute("CREATE TABLE stale_marker (id INTEGER)")
        stale_conn.execute("INSERT INTO stale_marker VALUES (1)")
        stale_conn.commit()
        stale_conn.close()

        cls.api_proc = subprocess.Popen(
            [
                "julia",
                "/app/api/tax_api.jl",
                "--host",
                "127.0.0.1",
                "--port",
                "8088",
                "--log",
                str(API_LOG),
            ]
        )
        wait_for_api("http://127.0.0.1:8088/health", timeout=120)

        cls.result = run_sales_tool(
            DATA_DIR / "sales.csv",
            DB_PATH,
            "http://127.0.0.1:8088",
            REPORT_DIR,
        )

    @classmethod
    def teardown_class(cls):
        proc = getattr(cls, "api_proc", None)
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    def test_julia_entrypoint_runs_successfully(self):
        """The submitted tool is the required Julia entrypoint and exits cleanly."""
        assert ENTRYPOINT.exists(), "Expected /app/workspace/src/sales_report.jl"
        content = ENTRYPOINT.read_text()
        assert ENTRYPOINT.suffix == ".jl"
        assert content.strip(), "sales_report.jl must not be empty"
        assert self.result.returncode == 0, self.result.stderr + self.result.stdout

    def test_clean_and_rejected_outputs_are_normalized(self):
        """Accepted rows are cleaned, taxed, and rejected rows use priority reasons."""
        clean_rows = [
            json.loads(line)
            for line in (REPORT_DIR / "clean_orders.jsonl").read_text().splitlines()
            if line.strip()
        ]
        expected_clean_rows = [
            {
                "source_line": 2,
                "order_id": "A100",
                "order_date": "2025-01-05",
                "month": "2025-01",
                "region": "West",
                "product": "Widget",
                "quantity": 2,
                "unit_price": "50.00",
                "discount_pct": "10.00",
                "gross_revenue": "100.00",
                "net_revenue": "90.00",
                "tax_rate_pct": "8.25",
                "tax_amount": "7.43",
                "total_with_tax": "97.43",
            },
            {
                "source_line": 3,
                "order_id": "A101",
                "order_date": "2025-01-09",
                "month": "2025-01",
                "region": "East",
                "product": "Gadget",
                "quantity": 3,
                "unit_price": "20.00",
                "discount_pct": "0.00",
                "gross_revenue": "60.00",
                "net_revenue": "60.00",
                "tax_rate_pct": "7.50",
                "tax_amount": "4.50",
                "total_with_tax": "64.50",
            },
            {
                "source_line": 5,
                "order_id": "A102",
                "order_date": "2025-02-01",
                "month": "2025-02",
                "region": "West",
                "product": "Widget",
                "quantity": 1,
                "unit_price": "100.00",
                "discount_pct": "25.00",
                "gross_revenue": "100.00",
                "net_revenue": "75.00",
                "tax_rate_pct": "8.75",
                "tax_amount": "6.56",
                "total_with_tax": "81.56",
            },
            {
                "source_line": 13,
                "order_id": "A109",
                "order_date": "2025-02-08",
                "month": "2025-02",
                "region": "South",
                "product": "Bundle",
                "quantity": 4,
                "unit_price": "12.50",
                "discount_pct": "20.00",
                "gross_revenue": "50.00",
                "net_revenue": "40.00",
                "tax_rate_pct": "7.25",
                "tax_amount": "2.90",
                "total_with_tax": "42.90",
            },
            {
                "source_line": 14,
                "order_id": "A110",
                "order_date": "2025-03-10",
                "month": "2025-03",
                "region": "Central",
                "product": "Widget",
                "quantity": 5,
                "unit_price": "10.00",
                "discount_pct": "5.00",
                "gross_revenue": "50.00",
                "net_revenue": "47.50",
                "tax_rate_pct": "6.85",
                "tax_amount": "3.25",
                "total_with_tax": "50.75",
            },
            {
                "source_line": 15,
                "order_id": "A111",
                "order_date": "2025-01-18",
                "month": "2025-01",
                "region": "West",
                "product": "Accessory",
                "quantity": 1,
                "unit_price": "20.00",
                "discount_pct": "0.00",
                "gross_revenue": "20.00",
                "net_revenue": "20.00",
                "tax_rate_pct": "8.25",
                "tax_amount": "1.65",
                "total_with_tax": "21.65",
            },
        ]
        expected_fields = set(expected_clean_rows[0]) | {"receipt_id"}
        receipt_ids = {
            entry["request"]["order_id"]: entry["response"]["receipt_id"]
            for entry in read_api_log()
            if entry["method"] == "POST" and entry["path"] == "/v1/receipts"
        }

        assert len(clean_rows) == len(expected_clean_rows)
        for row, expected in zip(clean_rows, expected_clean_rows):
            assert set(row) == expected_fields
            assert isinstance(row["source_line"], int)
            assert isinstance(row["quantity"], int)
            for field in ("order_id", "order_date", "month", "region", "product", "receipt_id"):
                assert isinstance(row[field], str)
            assert row["source_line"] == expected["source_line"]
            assert row["order_id"] == expected["order_id"]
            assert row["order_date"] == expected["order_date"]
            assert row["month"] == expected["month"]
            assert row["region"] == expected["region"]
            assert row["product"] == expected["product"]
            assert row["quantity"] == expected["quantity"]
            for field in (
                "unit_price",
                "discount_pct",
                "gross_revenue",
                "net_revenue",
                "tax_rate_pct",
                "tax_amount",
                "total_with_tax",
            ):
                assert decimal_value(row[field]) == Decimal(expected[field])
            assert row["receipt_id"] == receipt_ids[row["order_id"]]

        with open(REPORT_DIR / "rejected_rows.csv", newline="") as handle:
            rejected = list(csv.DictReader(handle))
        assert rejected == [
            {"line": "4", "order_id": "", "reason": "missing_order_id"},
            {"line": "6", "order_id": "A103", "reason": "bad_date"},
            {"line": "7", "order_id": "A104", "reason": "missing_region"},
            {"line": "8", "order_id": "A105", "reason": "missing_product"},
            {"line": "9", "order_id": "A106", "reason": "bad_quantity"},
            {"line": "10", "order_id": "A107", "reason": "bad_unit_price"},
            {"line": "11", "order_id": "A108", "reason": "bad_discount"},
            {"line": "12", "order_id": "A101", "reason": "duplicate_order_id"},
            {"line": "16", "order_id": "X999", "reason": "missing_region"},
        ]

        log = (REPORT_DIR / "run.log").read_text().strip()
        assert log == "processed=15 valid=6 rejected=9 receipts=6"

    def test_sqlite_database_schema_and_rows(self):
        """SQLite tables contain accepted orders, rejected rows, and API receipt payloads."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        tables = {
            row[0]
            for row in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        assert {"clean_orders", "rejected_orders", "api_receipts"} <= tables
        assert "stale_marker" not in tables

        columns = [
            row[1]
            for row in cursor.execute("PRAGMA table_info(clean_orders)").fetchall()
        ]
        assert set(columns) == {
            "source_line",
            "order_id",
            "order_date",
            "month",
            "region",
            "product",
            "quantity",
            "unit_price",
            "discount_pct",
            "gross_revenue",
            "net_revenue",
            "tax_rate_pct",
            "tax_amount",
            "total_with_tax",
            "receipt_id",
        }

        counts = {
            "clean": cursor.execute("SELECT COUNT(*) FROM clean_orders").fetchone()[0],
            "rejected": cursor.execute("SELECT COUNT(*) FROM rejected_orders").fetchone()[0],
            "receipts": cursor.execute("SELECT COUNT(*) FROM api_receipts").fetchone()[0],
        }
        assert counts == {"clean": 6, "rejected": 9, "receipts": 6}

        rejected_columns = {
            row[1]
            for row in cursor.execute("PRAGMA table_info(rejected_orders)").fetchall()
        }
        assert {"line", "order_id", "reason"} <= rejected_columns
        rejected_sample = cursor.execute(
            """
            SELECT line, order_id, reason
            FROM rejected_orders
            WHERE order_id = 'A103'
            """
        ).fetchone()
        assert rejected_sample == (6, "A103", "bad_date")

        row = cursor.execute(
            """
            SELECT tax_rate_pct, tax_amount, total_with_tax, receipt_id
            FROM clean_orders
            WHERE order_id = 'A102'
            """
        ).fetchone()
        assert row is not None
        assert decimal_value(row[0]) == Decimal("8.75")
        assert decimal_value(row[1]) == Decimal("6.56")
        assert decimal_value(row[2]) == Decimal("81.56")
        assert row[3].startswith("rcpt_")

        receipt_payloads = cursor.execute(
            "SELECT request_json, response_json FROM api_receipts WHERE order_id = 'A100'"
        ).fetchone()
        request_payload = json.loads(receipt_payloads[0])
        response_payload = json.loads(receipt_payloads[1])
        assert request_payload["order_id"] == "A100"
        assert request_payload["month"] == "2025-01"
        assert request_payload["region"] == "West"
        assert decimal_value(request_payload["net_revenue"]) == Decimal("90.00")
        assert decimal_value(request_payload["tax_amount"]) == Decimal("7.43")
        assert response_payload["receipt_id"].startswith("rcpt_")
        conn.close()

    def test_api_was_used_and_tax_rates_were_cached(self):
        """The tool calls the bundled API for unique rates and posts one receipt per accepted row."""
        entries = read_api_log()
        get_entries = [entry for entry in entries if entry["method"] == "GET" and entry["path"].startswith("/v1/tax-rate")]
        post_entries = [entry for entry in entries if entry["method"] == "POST" and entry["path"] == "/v1/receipts"]

        observed_pairs = sorted((entry["query"]["month"], entry["query"]["region"]) for entry in get_entries)
        assert observed_pairs == [
            ("2025-01", "East"),
            ("2025-01", "West"),
            ("2025-02", "South"),
            ("2025-02", "West"),
            ("2025-03", "Central"),
        ]
        assert len(post_entries) == 6
        assert sorted(entry["request"]["order_id"] for entry in post_entries) == [
            "A100",
            "A101",
            "A102",
            "A109",
            "A110",
            "A111",
        ]
        expected_receipt_payloads = {
            "A100": ("2025-01", "West", "90.00", "7.43"),
            "A101": ("2025-01", "East", "60.00", "4.50"),
            "A102": ("2025-02", "West", "75.00", "6.56"),
            "A109": ("2025-02", "South", "40.00", "2.90"),
            "A110": ("2025-03", "Central", "47.50", "3.25"),
            "A111": ("2025-01", "West", "20.00", "1.65"),
        }
        for entry in post_entries:
            payload = entry["request"]
            month, region, net_revenue, tax_amount = expected_receipt_payloads[payload["order_id"]]
            assert payload["month"] == month
            assert payload["region"] == region
            assert decimal_value(payload["net_revenue"]) == Decimal(net_revenue)
            assert decimal_value(payload["tax_amount"]) == Decimal(tax_amount)

    def test_regional_monthly_report(self):
        """regional_monthly.csv groups by month and region with weighted average discount."""
        with open(REPORT_DIR / "regional_monthly.csv", newline="") as handle:
            rows = list(csv.DictReader(handle))
        assert rows == [
            {
                "month": "2025-01",
                "region": "East",
                "orders": "1",
                "units": "3",
                "gross_revenue": "60.00",
                "net_revenue": "60.00",
                "tax_amount": "4.50",
                "total_with_tax": "64.50",
                "avg_discount_pct": "0.00",
            },
            {
                "month": "2025-01",
                "region": "West",
                "orders": "2",
                "units": "3",
                "gross_revenue": "120.00",
                "net_revenue": "110.00",
                "tax_amount": "9.08",
                "total_with_tax": "119.08",
                "avg_discount_pct": "8.33",
            },
            {
                "month": "2025-02",
                "region": "South",
                "orders": "1",
                "units": "4",
                "gross_revenue": "50.00",
                "net_revenue": "40.00",
                "tax_amount": "2.90",
                "total_with_tax": "42.90",
                "avg_discount_pct": "20.00",
            },
            {
                "month": "2025-02",
                "region": "West",
                "orders": "1",
                "units": "1",
                "gross_revenue": "100.00",
                "net_revenue": "75.00",
                "tax_amount": "6.56",
                "total_with_tax": "81.56",
                "avg_discount_pct": "25.00",
            },
            {
                "month": "2025-03",
                "region": "Central",
                "orders": "1",
                "units": "5",
                "gross_revenue": "50.00",
                "net_revenue": "47.50",
                "tax_amount": "3.25",
                "total_with_tax": "50.75",
                "avg_discount_pct": "5.00",
            },
        ]

    def test_product_summary_and_tax_audit(self):
        """JSON reports are pretty-printed, sorted, and reconcile totals."""
        product_raw = (REPORT_DIR / "product_summary.json").read_text()
        assert product_raw.startswith("[\n  {")
        products = json.loads(product_raw)
        expected_products = [
            {
                "product": "Widget",
                "orders": 3,
                "units": 8,
                "gross_revenue": "250.00",
                "net_revenue": "212.50",
                "tax_amount": "17.24",
                "total_with_tax": "229.74",
                "avg_net_revenue_per_unit": "26.56",
            },
            {
                "product": "Gadget",
                "orders": 1,
                "units": 3,
                "gross_revenue": "60.00",
                "net_revenue": "60.00",
                "tax_amount": "4.50",
                "total_with_tax": "64.50",
                "avg_net_revenue_per_unit": "20.00",
            },
            {
                "product": "Bundle",
                "orders": 1,
                "units": 4,
                "gross_revenue": "50.00",
                "net_revenue": "40.00",
                "tax_amount": "2.90",
                "total_with_tax": "42.90",
                "avg_net_revenue_per_unit": "10.00",
            },
            {
                "product": "Accessory",
                "orders": 1,
                "units": 1,
                "gross_revenue": "20.00",
                "net_revenue": "20.00",
                "tax_amount": "1.65",
                "total_with_tax": "21.65",
                "avg_net_revenue_per_unit": "20.00",
            },
        ]
        assert len(products) == len(expected_products)
        decimal_product_fields = {
            "gross_revenue",
            "net_revenue",
            "tax_amount",
            "total_with_tax",
            "avg_net_revenue_per_unit",
        }
        for product, expected in zip(products, expected_products):
            assert set(expected) <= set(product)
            assert product["product"] == expected["product"]
            assert product["orders"] == expected["orders"]
            assert product["units"] == expected["units"]
            for field in decimal_product_fields:
                assert decimal_value(product[field]) == Decimal(expected[field])

        audit_raw = (REPORT_DIR / "tax_audit.json").read_text()
        assert audit_raw.startswith("{\n  ")
        audit = json.loads(audit_raw)
        assert audit["top_product"] == "Widget"
        assert audit["overall"]["orders"] == 6
        assert audit["overall"]["rejected_rows"] == 9
        assert decimal_value(audit["overall"]["total_net_revenue"]) == Decimal("332.50")
        assert decimal_value(audit["overall"]["total_tax"]) == Decimal("26.29")
        assert decimal_value(audit["overall"]["total_with_tax"]) == Decimal("358.79")
        expected_tax_by_region = [
            {
                "month": "2025-01",
                "region": "East",
                "tax_rate_pct": "7.50",
                "net_revenue": "60.00",
                "tax_amount": "4.50",
            },
            {
                "month": "2025-01",
                "region": "West",
                "tax_rate_pct": "8.25",
                "net_revenue": "110.00",
                "tax_amount": "9.08",
            },
            {
                "month": "2025-02",
                "region": "South",
                "tax_rate_pct": "7.25",
                "net_revenue": "40.00",
                "tax_amount": "2.90",
            },
            {
                "month": "2025-02",
                "region": "West",
                "tax_rate_pct": "8.75",
                "net_revenue": "75.00",
                "tax_amount": "6.56",
            },
            {
                "month": "2025-03",
                "region": "Central",
                "tax_rate_pct": "6.85",
                "net_revenue": "47.50",
                "tax_amount": "3.25",
            },
        ]
        assert len(audit["tax_by_region"]) == len(expected_tax_by_region)
        for actual, expected in zip(audit["tax_by_region"], expected_tax_by_region):
            assert set(expected) <= set(actual)
            assert actual["month"] == expected["month"]
            assert actual["region"] == expected["region"]
            for field in ("tax_rate_pct", "net_revenue", "tax_amount"):
                assert decimal_value(actual[field]) == Decimal(expected[field])

    def test_no_accepted_orders_reports_null_top_product(self):
        """All-invalid input still produces valid empty reports without stale DB rows."""
        empty_input = DATA_DIR / "sales_empty.csv"
        empty_db = DATA_DIR / "sales_empty.db"
        empty_reports = WORKSPACE / "empty_reports"
        shutil.rmtree(empty_reports, ignore_errors=True)
        empty_input.write_text(
            "\n".join(
                [
                    "order_id,order_date,region,product,quantity,unit_price,discount_pct",
                    ",2025-05-01,West,Widget,1,10.00,0",
                    "C301,not-a-date,West,Widget,1,10.00,0",
                    "C302,2025-05-03,West,Widget,0,10.00,0",
                ]
            )
            + "\n"
        )

        stale_conn = sqlite3.connect(empty_db)
        stale_conn.execute("CREATE TABLE stale_marker (id INTEGER)")
        stale_conn.commit()
        stale_conn.close()

        result = run_sales_tool(
            empty_input,
            empty_db,
            "http://127.0.0.1:8088",
            empty_reports,
        )
        assert result.returncode == 0, result.stderr + result.stdout

        assert (empty_reports / "clean_orders.jsonl").read_text() == ""
        with open(empty_reports / "regional_monthly.csv", newline="") as handle:
            assert list(csv.DictReader(handle)) == []
        assert json.loads((empty_reports / "product_summary.json").read_text()) == []
        audit = json.loads((empty_reports / "tax_audit.json").read_text())
        assert audit["top_product"] is None
        assert audit["tax_by_region"] == []
        assert audit["overall"] == {
            "orders": 0,
            "rejected_rows": 3,
            "total_net_revenue": 0,
            "total_tax": 0,
            "total_with_tax": 0,
        }
        assert (empty_reports / "run.log").read_text().strip() == "processed=3 valid=0 rejected=3 receipts=0"

        conn = sqlite3.connect(empty_db)
        try:
            tables = {
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            assert "stale_marker" not in tables
            assert conn.execute("SELECT COUNT(*) FROM clean_orders").fetchone()[0] == 0
            assert conn.execute("SELECT COUNT(*) FROM rejected_orders").fetchone()[0] == 3
            assert conn.execute("SELECT COUNT(*) FROM api_receipts").fetchone()[0] == 0
        finally:
            conn.close()

    def test_second_dataset_prevents_fixture_hardcoding(self):
        """A different input file on a different API port is computed, not replayed."""
        alt_input = DATA_DIR / "sales_alt.csv"
        alt_db = DATA_DIR / "sales_alt.db"
        alt_reports = WORKSPACE / "alt_reports"
        shutil.rmtree(alt_reports, ignore_errors=True)
        ALT_API_LOG.unlink(missing_ok=True)
        alt_input.write_text(
            "\n".join(
                [
                    "order_id,order_date,region,product,quantity,unit_price,discount_pct",
                    "B200,2025-04-02,New York,Consulting,2,19.99,10",
                    "B201,2025-04-03,West,Widget,1,33.335,0",
                    "B202,2025-04-04,West,Widget,2,10.00,50",
                    "B201,2025-04-05,West,Widget,1,1.00,0",
                    "B203,2025-04-06,South,Gizmo,3,12.345,10",
                    "B204,2025-04-07,South,Alpha,1,10.00,0",
                    "B205,2025-04-08,South,Beta,1,10.00,0",
                ]
            )
            + "\n"
        )

        alt_proc = subprocess.Popen(
            [
                "julia",
                "/app/api/tax_api.jl",
                "--host",
                "127.0.0.1",
                "--port",
                "8090",
                "--log",
                str(ALT_API_LOG),
            ]
        )
        try:
            wait_for_api("http://127.0.0.1:8090/health", timeout=120)
            result = run_sales_tool(
                alt_input,
                alt_db,
                "http://127.0.0.1:8090",
                alt_reports,
            )
            assert result.returncode == 0, result.stderr + result.stdout

            clean_rows = [
                json.loads(line)
                for line in (alt_reports / "clean_orders.jsonl").read_text().splitlines()
                if line.strip()
            ]
            assert [row["order_id"] for row in clean_rows] == [
                "B200",
                "B201",
                "B202",
                "B203",
                "B204",
                "B205",
            ]

            with open(alt_reports / "regional_monthly.csv", newline="") as handle:
                regional_rows = list(csv.DictReader(handle))
            assert regional_rows == [
                {
                    "month": "2025-04",
                    "region": "New York",
                    "orders": "1",
                    "units": "2",
                    "gross_revenue": "39.98",
                    "net_revenue": "35.98",
                    "tax_amount": "1.80",
                    "total_with_tax": "37.78",
                    "avg_discount_pct": "10.00",
                },
                {
                    "month": "2025-04",
                    "region": "South",
                    "orders": "3",
                    "units": "5",
                    "gross_revenue": "57.04",
                    "net_revenue": "53.34",
                    "tax_amount": "3.73",
                    "total_with_tax": "57.07",
                    "avg_discount_pct": "6.49",
                },
                {
                    "month": "2025-04",
                    "region": "West",
                    "orders": "2",
                    "units": "3",
                    "gross_revenue": "53.34",
                    "net_revenue": "43.34",
                    "tax_amount": "3.68",
                    "total_with_tax": "47.02",
                    "avg_discount_pct": "18.75",
                },
            ]

            products = json.loads((alt_reports / "product_summary.json").read_text())
            assert [product["product"] for product in products] == [
                "Widget",
                "Consulting",
                "Gizmo",
                "Alpha",
                "Beta",
            ]
            assert decimal_value(products[0]["total_with_tax"]) == Decimal("47.02")
            assert decimal_value(products[0]["avg_net_revenue_per_unit"]) == Decimal("14.45")
            assert decimal_value(products[3]["total_with_tax"]) == Decimal("10.70")
            assert decimal_value(products[4]["total_with_tax"]) == Decimal("10.70")

            audit = json.loads((alt_reports / "tax_audit.json").read_text())
            assert audit["top_product"] == "Widget"
            assert audit["overall"]["orders"] == 6
            assert audit["overall"]["rejected_rows"] == 1
            assert decimal_value(audit["overall"]["total_net_revenue"]) == Decimal("132.66")
            assert decimal_value(audit["overall"]["total_tax"]) == Decimal("9.21")
            assert decimal_value(audit["overall"]["total_with_tax"]) == Decimal("141.87")

            entries = [
                json.loads(line)
                for line in ALT_API_LOG.read_text().splitlines()
                if line.strip()
            ]
            get_pairs = sorted(
                (entry["query"]["month"], entry["query"]["region"])
                for entry in entries
                if entry["method"] == "GET"
            )
            post_orders = sorted(
                entry["request"]["order_id"]
                for entry in entries
                if entry["method"] == "POST"
            )
            assert get_pairs == [
                ("2025-04", "New York"),
                ("2025-04", "South"),
                ("2025-04", "West"),
            ]
            assert post_orders == ["B200", "B201", "B202", "B203", "B204", "B205"]
        finally:
            alt_proc.terminate()
            try:
                alt_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                alt_proc.kill()
