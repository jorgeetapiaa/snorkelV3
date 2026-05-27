"""Verifier suite for go-freight-alloc-auditor.

Anti-cheating notes
-------------------
1. A reference allocator recomputes the expected report from the raw input
   data at test time. Hardcoded JSON will not pass unless the agent's binary
   actually reproduces outputs from the live inputs.
2. The verifier wipes /app/output and re-runs the agent's binary before
   checking outputs. Pre-seeded files are eliminated.
3. The CLI contract (exactly two positional args, non-zero on bad args) is
   tested end-to-end.
4. The binary's mtime must be newer than the source mtimes, ruling out
   prebuilt binaries shipped with dummy sources.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import stat
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

DATA_DIR = Path("/app/freight/data")
OUT_DIR = Path("/app/output")
BUILD_DIR = Path("/app/build")
BINARY_PATH = BUILD_DIR / "freightalloc"

REPORT_PATH = OUT_DIR / "report.json"

WAREHOUSES_DIR = DATA_DIR / "warehouses"
ORDERS_DIR = DATA_DIR / "orders"
ROUTES_DIR = DATA_DIR / "routes"
CONFIG_PATH = DATA_DIR / "config.json"
PRODUCTS_PATH = DATA_DIR / "products.json"

EXPECTED_INPUT_HASHES: dict[Path, str] = {}


def _compute_input_hashes() -> dict[Path, str]:
    """Walk all data files and compute SHA-256 for each."""
    hashes: dict[Path, str] = {}
    for root, _dirs, files in os.walk(DATA_DIR):
        for fname in sorted(files):
            fpath = Path(root) / fname
            hashes[fpath] = hashlib.sha256(fpath.read_bytes()).hexdigest()
    return hashes


EXPECTED_INPUT_HASHES = _compute_input_hashes()

# Canonical section hashes from the reference allocator on the pinned fixture set.
EXPECTED_REPORT_FILE_HASH = (
    "6f24a5761eadea47e9d22e76844fdaf4d27f6b939e5d674ef443db9c303c5acc"
)
EXPECTED_FIELD_HASHES: dict[str, str] = {
    "allocations": (
        "18f3d87a0bfa6a1e6ae0e64cc1b1dea2caaf7fd819c6b205b80abb0d14044f09"
    ),
    "summary": (
        "d499466d705fc1985dd91320717cf899e96c95a01e4abd0e1ad66dcfcb1f9e04"
    ),
    "violations": (
        "33cae78c7dc9f8e7f79ae18abb3240a0c5599b2e5211e1b329d8218caa9dab67"
    ),
    "warehouse_utilization": (
        "dd003bd5a36d16a62bf48cd3b3b4d26849fd45ef1c6553a7133b7d237318a039"
    ),
}


def field_hash(obj: Any) -> str:
    """SHA-256 of canonical JSON for a report section."""
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def sha256_of(path: Path) -> str:
    """Return hex SHA-256 digest of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    """Load a JSON file and return parsed content."""
    return json.loads(path.read_text(encoding="utf-8"))


def round_two(val: float) -> float:
    """Round to two decimal places using round-half-away-from-zero."""
    return math.floor(val * 100 + 0.5) / 100


def is_strictly_formatted(path: Path) -> tuple[bool, str]:
    """Check that a file is canonical JSON."""
    raw = path.read_bytes()
    if not raw.endswith(b"\n"):
        return False, f"{path} missing trailing newline"
    try:
        decoded = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return False, f"{path} not utf-8: {exc}"
    payload = json.loads(decoded)
    canonical = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    if decoded != canonical:
        return False, f"{path} not in canonical 2-space sorted-keys form"
    return True, ""


# ---------------------------------------------------------------------------
# Reference allocator
# ---------------------------------------------------------------------------


def reference_report() -> dict[str, Any]:
    """Recompute the expected report from raw input data."""
    warehouses = []
    for fpath in sorted(WAREHOUSES_DIR.glob("*.json")):
        warehouses.append(load_json(fpath))

    all_orders: list[dict] = []
    for fpath in sorted(ORDERS_DIR.glob("*.json")):
        batch = load_json(fpath)
        all_orders.extend(batch["orders"])

    all_routes: list[dict] = []
    for fpath in sorted(ROUTES_DIR.glob("*.json")):
        rf = load_json(fpath)
        all_routes.extend(rf["routes"])

    config = load_json(CONFIG_PATH)
    products_file = load_json(PRODUCTS_PATH)
    valid_products = {p["product_id"] for p in products_file["products"]}

    route_map: dict[tuple[str, str], float] = {}
    for rt in all_routes:
        key = (rt["from_warehouse"], rt["to_destination"])
        if key not in route_map or rt["cost_per_unit"] < route_map[key]:
            route_map[key] = rt["cost_per_unit"]

    initial_stock: dict[str, dict[str, int]] = {}
    for wh in warehouses:
        initial_stock[wh["warehouse_id"]] = {}
        for se in wh["stock"]:
            initial_stock[wh["warehouse_id"]][se["product_id"]] = se["quantity"]

    reserved: dict[str, dict[str, int]] = {}
    for rs in config["reserved_stock"]:
        reserved.setdefault(rs["warehouse_id"], {})
        reserved[rs["warehouse_id"]][rs["product_id"]] = (
            reserved[rs["warehouse_id"]].get(rs["product_id"], 0) + rs["reserved_qty"]
        )

    cum_allocated: dict[str, dict[str, int]] = {}
    for wh in warehouses:
        cum_allocated[wh["warehouse_id"]] = {}

    all_orders.sort(key=lambda od: (od["priority"], od["order_id"]))

    allocations: list[dict] = []
    violations: list[dict] = []
    total_items_shipped = 0
    total_shipping_cost = 0.0
    fulfilled_count = 0
    partial_count = 0
    unfulfilled_count = 0

    for order in all_orders:
        if order["product_id"] not in valid_products:
            violations.append({
                "details": "product not found in catalog",
                "order_id": order["order_id"],
                "product_id": order["product_id"],
                "type": "invalid_product",
            })
            allocations.append({
                "bulk_discount_applied": False,
                "order_id": order["order_id"],
                "product_id": order["product_id"],
                "requested_qty": order["quantity"],
                "shipments": [],
                "status": "unfulfilled",
                "total_cost": 0,
            })
            unfulfilled_count += 1
            continue

        candidates = []
        for wh in warehouses:
            wh_id = wh["warehouse_id"]
            stock_qty = initial_stock[wh_id].get(order["product_id"], 0)
            res_qty = reserved.get(wh_id, {}).get(order["product_id"], 0)
            alloc_qty = cum_allocated[wh_id].get(order["product_id"], 0)
            avail = stock_qty - res_qty - alloc_qty
            if avail <= 0:
                continue
            rk = (wh_id, order["destination"])
            if rk not in route_map:
                continue
            candidates.append((wh_id, avail, route_map[rk]))

        candidates.sort(key=lambda cd: (cd[2], cd[0]))

        remaining = order["quantity"]
        shipments: list[dict] = []
        subtotal = 0.0

        for wh_id, avail, cost in candidates:
            if remaining <= 0:
                break
            qty = min(avail, remaining)
            line_cost = qty * cost
            shipments.append({
                "cost_per_unit": cost,
                "line_cost": line_cost,
                "quantity": qty,
                "warehouse_id": wh_id,
            })
            subtotal += line_cost
            cum_allocated[wh_id][order["product_id"]] = (
                cum_allocated[wh_id].get(order["product_id"], 0) + qty
            )
            remaining -= qty

        shipments.sort(key=lambda sh: sh["warehouse_id"])

        shipped = order["quantity"] - remaining
        bulk_applied = order["quantity"] >= config["bulk_threshold"]
        final_cost = subtotal
        if bulk_applied:
            final_cost = subtotal * (1.0 - config["bulk_discount_pct"] / 100.0)
        final_cost = round_two(final_cost)

        if remaining == 0:
            order_status = "fulfilled"
            fulfilled_count += 1
        elif shipped > 0:
            order_status = "partial"
            partial_count += 1
        else:
            order_status = "unfulfilled"
            unfulfilled_count += 1

        total_items_shipped += shipped
        total_shipping_cost += final_cost

        allocations.append({
            "bulk_discount_applied": bulk_applied,
            "order_id": order["order_id"],
            "product_id": order["product_id"],
            "requested_qty": order["quantity"],
            "shipments": shipments,
            "status": order_status,
            "total_cost": final_cost,
        })

    allocations.sort(key=lambda al: al["order_id"])
    violations.sort(key=lambda vl: vl["order_id"])

    wh_util: dict[str, dict[str, Any]] = {}
    for wh in warehouses:
        wh_id = wh["warehouse_id"]
        total_stock = sum(se["quantity"] for se in wh["stock"])
        total_alloc = sum(cum_allocated[wh_id].values())
        remain = total_stock - total_alloc
        pct = round_two(total_alloc / total_stock * 100.0) if total_stock > 0 else 0
        wh_util[wh_id] = {
            "allocated": total_alloc,
            "initial_stock": total_stock,
            "remaining": remain,
            "utilization_pct": pct,
        }

    wh_ids_sorted = sorted(wh_util.keys())
    most_util = wh_ids_sorted[0]
    least_util = wh_ids_sorted[0]
    for wh_id in wh_ids_sorted:
        if wh_util[wh_id]["utilization_pct"] > wh_util[most_util]["utilization_pct"]:
            most_util = wh_id
        elif (
            wh_util[wh_id]["utilization_pct"] == wh_util[most_util]["utilization_pct"]
            and wh_id < most_util
        ):
            most_util = wh_id
        if wh_util[wh_id]["utilization_pct"] < wh_util[least_util]["utilization_pct"]:
            least_util = wh_id
        elif (
            wh_util[wh_id]["utilization_pct"] == wh_util[least_util]["utilization_pct"]
            and wh_id < least_util
        ):
            least_util = wh_id

    summary = {
        "fulfilled_count": fulfilled_count,
        "least_utilized_warehouse": least_util,
        "most_utilized_warehouse": most_util,
        "partial_count": partial_count,
        "total_items_shipped": total_items_shipped,
        "total_orders": len(all_orders),
        "total_shipping_cost": round_two(total_shipping_cost),
        "unfulfilled_count": unfulfilled_count,
    }

    return {
        "allocations": allocations,
        "summary": summary,
        "violations": violations,
        "warehouse_utilization": wh_util,
    }


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def expected_report() -> dict[str, Any]:
    """Compute expected report from raw input data."""
    return reference_report()


@pytest.fixture(scope="session")
def binary_run_outputs() -> dict[str, Any]:
    """Wipe /app/output, run agent binary, return metadata."""
    assert BINARY_PATH.exists(), (
        f"binary not found at {BINARY_PATH}; agent must build Go sources"
    )
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    start = time.time()
    proc = subprocess.run(
        [str(BINARY_PATH), str(DATA_DIR), str(OUT_DIR)],
        capture_output=True, text=True, timeout=120,
    )
    return {
        "start": start,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


# ---------------------------------------------------------------------------
# TestReportStructure
# ---------------------------------------------------------------------------


class TestReportStructure:
    """Structural and formatting checks on the output report."""

    def test_output_file_exists(self, binary_run_outputs: dict) -> None:
        """The report JSON must exist after a successful run."""
        assert binary_run_outputs["returncode"] == 0, (
            f"binary failed: rc={binary_run_outputs['returncode']} "
            f"stderr={binary_run_outputs['stderr']!r}"
        )
        assert REPORT_PATH.exists(), f"output missing: {REPORT_PATH}"

    def test_output_valid_json(self, binary_run_outputs: dict) -> None:
        """The output must be valid JSON."""
        assert binary_run_outputs["returncode"] == 0
        load_json(REPORT_PATH)

    def test_output_required_keys(self, binary_run_outputs: dict) -> None:
        """Report must contain exactly the four required top-level keys."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        expected_keys = {"allocations", "summary", "violations", "warehouse_utilization"}
        assert set(doc.keys()) == expected_keys

    def test_output_no_extra_keys(self, binary_run_outputs: dict) -> None:
        """No extra top-level keys beyond the four required ones."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        extras = set(doc.keys()) - {
            "allocations", "summary", "violations", "warehouse_utilization"
        }
        assert not extras, f"unexpected keys: {sorted(extras)}"

    def test_output_canonical_formatting(self, binary_run_outputs: dict) -> None:
        """Output must be 2-space, sort-keys, ASCII-only, trailing-newline JSON."""
        assert binary_run_outputs["returncode"] == 0
        ok, msg = is_strictly_formatted(REPORT_PATH)
        assert ok, msg

    def test_output_sorted_keys_at_depth(self, binary_run_outputs: dict) -> None:
        """Every object at every depth must have lexicographically sorted keys."""
        assert binary_run_outputs["returncode"] == 0
        raw = REPORT_PATH.read_text(encoding="utf-8")
        canonical = json.dumps(
            json.loads(raw), indent=2, sort_keys=True, ensure_ascii=True
        ) + "\n"
        assert raw == canonical

    def test_output_ascii_only(self, binary_run_outputs: dict) -> None:
        """Every byte in the output must be pure ASCII."""
        assert binary_run_outputs["returncode"] == 0
        raw = REPORT_PATH.read_bytes()
        for idx, byte_val in enumerate(raw):
            assert byte_val < 0x80, (
                f"byte {idx} = 0x{byte_val:02x} is non-ASCII"
            )

    def test_output_report_file_hash(self, binary_run_outputs: dict) -> None:
        """Full report file bytes must match the reference snapshot hash."""
        assert binary_run_outputs["returncode"] == 0
        actual = sha256_of(REPORT_PATH)
        assert actual == EXPECTED_REPORT_FILE_HASH, (
            f"report.json hash {actual} != {EXPECTED_REPORT_FILE_HASH}"
        )

    def test_section_field_hashes(self, binary_run_outputs: dict) -> None:
        """Each top-level section must match pinned canonical section hashes."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for key, expected in EXPECTED_FIELD_HASHES.items():
            actual = field_hash(doc[key])
            assert actual == expected, (
                f"section {key!r} hash {actual} != {expected}"
            )


# ---------------------------------------------------------------------------
# TestInputIntegrity
# ---------------------------------------------------------------------------


class TestInputIntegrity:
    """Ensure input files have not been tampered with."""

    def test_inputs_unchanged(self) -> None:
        """All input data files must match their snapshot SHA-256 hashes."""
        for path, expected in EXPECTED_INPUT_HASHES.items():
            assert path.exists(), f"input missing: {path}"
            actual = sha256_of(path)
            assert actual == expected, (
                f"input {path} hash changed: {actual} != {expected}"
            )


# ---------------------------------------------------------------------------
# TestBinaryContract
# ---------------------------------------------------------------------------


class TestBinaryContract:
    """CLI contract and build provenance checks."""

    def test_binary_built_and_executable(self) -> None:
        """Agent must have built a Go binary at the expected path."""
        assert BINARY_PATH.exists(), f"binary not found at {BINARY_PATH}"
        mode = BINARY_PATH.stat().st_mode
        assert mode & stat.S_IXUSR, f"{BINARY_PATH} not executable"
        assert BINARY_PATH.stat().st_size > 1024, (
            f"{BINARY_PATH} suspiciously small ({BINARY_PATH.stat().st_size} bytes)"
        )

    def test_binary_runs_cleanly(self, binary_run_outputs: dict) -> None:
        """The binary must exit 0 when given valid input directories."""
        rc = binary_run_outputs["returncode"]
        assert rc == 0, (
            f"binary exited rc={rc} "
            f"stderr={binary_run_outputs['stderr']!r}"
        )

    def test_binary_rejects_wrong_arg_count(self, tmp_path: Path) -> None:
        """Binary must exit non-zero with 0, 1, or 3 arguments."""
        for nargs in (0, 1, 3):
            argv = [str(BINARY_PATH)]
            if nargs >= 1:
                argv.append(str(tmp_path / "data"))
            if nargs >= 2:
                argv.append(str(tmp_path / "out"))
            if nargs >= 3:
                argv.append("extra")
            proc = subprocess.run(argv, capture_output=True, text=True, timeout=30)
            assert proc.returncode != 0, (
                f"binary should fail on {nargs} arg(s); got rc=0"
            )

    def test_binary_is_newer_than_sources(self) -> None:
        """Binary mtime must be >= all Go source file mtimes."""
        src_dir = Path("/app/cmd")
        src_files = list(src_dir.rglob("*.go"))
        assert src_files, "no Go source files found under /app/cmd"
        bin_mtime = BINARY_PATH.stat().st_mtime
        max_src = max(f.stat().st_mtime for f in src_files)
        assert bin_mtime >= max_src, (
            f"binary mtime {bin_mtime} older than source mtime {max_src}"
        )

    def test_output_fresh_after_run(self, binary_run_outputs: dict) -> None:
        """Output file must be newer than the test start time."""
        assert binary_run_outputs["returncode"] == 0
        assert REPORT_PATH.exists()
        mtime = REPORT_PATH.stat().st_mtime
        assert mtime + 1.0 >= binary_run_outputs["start"]


# ---------------------------------------------------------------------------
# TestAllocations
# ---------------------------------------------------------------------------


class TestAllocations:
    """Verify allocation logic against the live reference."""

    def test_allocations_match_reference(
        self, binary_run_outputs: dict, expected_report: dict
    ) -> None:
        """Every allocation entry must match the reference exactly."""
        assert binary_run_outputs["returncode"] == 0
        actual = load_json(REPORT_PATH)
        assert actual["allocations"] == expected_report["allocations"]

    def test_allocations_sorted_by_order_id(
        self, binary_run_outputs: dict
    ) -> None:
        """Allocations array must be sorted by order_id."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        ids = [al["order_id"] for al in doc["allocations"]]
        assert ids == sorted(ids)

    def test_allocation_count_equals_order_count(
        self, binary_run_outputs: dict, expected_report: dict
    ) -> None:
        """One allocation entry per order."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        assert len(doc["allocations"]) == expected_report["summary"]["total_orders"]

    def test_shipments_sorted_by_warehouse_id(
        self, binary_run_outputs: dict
    ) -> None:
        """Within each allocation, shipments must be sorted by warehouse_id."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for al in doc["allocations"]:
            wh_ids = [sh["warehouse_id"] for sh in al["shipments"]]
            assert wh_ids == sorted(wh_ids), (
                f"order {al['order_id']} shipments not sorted"
            )

    def test_fulfilled_orders_have_full_quantity(
        self, binary_run_outputs: dict
    ) -> None:
        """Fulfilled orders must have shipped quantity equal to requested."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for al in doc["allocations"]:
            if al["status"] == "fulfilled":
                shipped = sum(sh["quantity"] for sh in al["shipments"])
                assert shipped == al["requested_qty"], (
                    f"order {al['order_id']} fulfilled but shipped "
                    f"{shipped} != requested {al['requested_qty']}"
                )

    def test_partial_orders_have_less_than_requested(
        self, binary_run_outputs: dict
    ) -> None:
        """Partial orders must have shipped less than requested but more than zero."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for al in doc["allocations"]:
            if al["status"] == "partial":
                shipped = sum(sh["quantity"] for sh in al["shipments"])
                assert 0 < shipped < al["requested_qty"], (
                    f"order {al['order_id']} partial but shipped={shipped}"
                )

    def test_unfulfilled_orders_have_zero_shipments(
        self, binary_run_outputs: dict
    ) -> None:
        """Unfulfilled orders must have empty shipments array."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for al in doc["allocations"]:
            if al["status"] == "unfulfilled":
                assert al["shipments"] == [], (
                    f"order {al['order_id']} unfulfilled but has shipments"
                )

    def test_line_costs_equal_qty_times_rate(
        self, binary_run_outputs: dict
    ) -> None:
        """Each shipment line_cost must equal quantity * cost_per_unit."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for al in doc["allocations"]:
            for sh in al["shipments"]:
                expected = sh["quantity"] * sh["cost_per_unit"]
                assert abs(sh["line_cost"] - expected) < 0.001, (
                    f"order {al['order_id']} warehouse {sh['warehouse_id']}: "
                    f"line_cost {sh['line_cost']} != {sh['quantity']}*{sh['cost_per_unit']}"
                )

    def test_bulk_discount_applied_correctly(
        self, binary_run_outputs: dict, expected_report: dict
    ) -> None:
        """Bulk discount flag and cost computation must match reference."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        config = load_json(CONFIG_PATH)
        for al in doc["allocations"]:
            expected_bulk = al["requested_qty"] >= config["bulk_threshold"]
            assert al["bulk_discount_applied"] == expected_bulk, (
                f"order {al['order_id']} bulk_discount_applied "
                f"expected={expected_bulk} got={al['bulk_discount_applied']}"
            )

    def test_route_duplicate_uses_minimum_cost(
        self, binary_run_outputs: dict
    ) -> None:
        """Duplicate gamma→London routes must use the lower cost_per_unit."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        by_id = {al["order_id"]: al for al in doc["allocations"]}
        ord002 = by_id["ORD-002"]
        gamma = next(
            sh for sh in ord002["shipments"] if sh["warehouse_id"] == "gamma"
        )
        assert gamma["cost_per_unit"] == 3.0, (
            f"ORD-002 gamma cost {gamma['cost_per_unit']} != 3.0 (min route)"
        )

    def test_partial_bulk_total_cost_ord012(
        self, binary_run_outputs: dict
    ) -> None:
        """ORD-012 is partial with bulk discount on requested quantity."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        by_id = {al["order_id"]: al for al in doc["allocations"]}
        al = by_id["ORD-012"]
        assert al["status"] == "partial"
        assert al["bulk_discount_applied"] is True
        assert al["total_cost"] == 1020.0


# ---------------------------------------------------------------------------
# TestViolations
# ---------------------------------------------------------------------------


class TestViolations:
    """Verify violation detection."""

    def test_violations_match_reference(
        self, binary_run_outputs: dict, expected_report: dict
    ) -> None:
        """Violations array must match the reference exactly."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        assert doc["violations"] == expected_report["violations"]

    def test_invalid_product_violation_present(
        self, binary_run_outputs: dict
    ) -> None:
        """At least one invalid_product violation must exist in the dataset."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        inv_types = [vl["type"] for vl in doc["violations"]]
        assert "invalid_product" in inv_types

    def test_violations_sorted_by_order_id(
        self, binary_run_outputs: dict
    ) -> None:
        """Violations must be sorted by order_id."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        ids = [vl["order_id"] for vl in doc["violations"]]
        assert ids == sorted(ids)


# ---------------------------------------------------------------------------
# TestWarehouseUtilization
# ---------------------------------------------------------------------------


class TestWarehouseUtilization:
    """Verify warehouse utilization metrics."""

    def test_utilization_match_reference(
        self, binary_run_outputs: dict, expected_report: dict
    ) -> None:
        """Warehouse utilization must match the reference exactly."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        assert doc["warehouse_utilization"] == expected_report["warehouse_utilization"]

    def test_utilization_has_all_warehouses(
        self, binary_run_outputs: dict
    ) -> None:
        """Every warehouse must appear in the utilization map."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for fpath in WAREHOUSES_DIR.glob("*.json"):
            wh = load_json(fpath)
            assert wh["warehouse_id"] in doc["warehouse_utilization"]

    def test_remaining_equals_initial_minus_allocated(
        self, binary_run_outputs: dict
    ) -> None:
        """remaining must equal initial_stock minus allocated for every warehouse."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for wh_id, util in doc["warehouse_utilization"].items():
            assert util["remaining"] == util["initial_stock"] - util["allocated"], (
                f"warehouse {wh_id}: remaining mismatch"
            )

    def test_utilization_pct_formula(
        self, binary_run_outputs: dict
    ) -> None:
        """utilization_pct must equal round(allocated/initial_stock*100, 2)."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        for wh_id, util in doc["warehouse_utilization"].items():
            if util["initial_stock"] > 0:
                expected = round_two(
                    util["allocated"] / util["initial_stock"] * 100.0
                )
                assert util["utilization_pct"] == expected, (
                    f"warehouse {wh_id}: pct {util['utilization_pct']} "
                    f"!= expected {expected}"
                )


# ---------------------------------------------------------------------------
# TestSummary
# ---------------------------------------------------------------------------


class TestSummary:
    """Verify summary metrics."""

    def test_summary_match_reference(
        self, binary_run_outputs: dict, expected_report: dict
    ) -> None:
        """Summary must match the reference exactly."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        assert doc["summary"] == expected_report["summary"]

    def test_status_counts_consistent(
        self, binary_run_outputs: dict
    ) -> None:
        """fulfilled + partial + unfulfilled must equal total_orders."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        sm = doc["summary"]
        assert (
            sm["fulfilled_count"] + sm["partial_count"] + sm["unfulfilled_count"]
            == sm["total_orders"]
        )

    def test_total_items_shipped_consistent(
        self, binary_run_outputs: dict
    ) -> None:
        """total_items_shipped must equal sum of shipped quantities."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        total = sum(
            sum(sh["quantity"] for sh in al["shipments"])
            for al in doc["allocations"]
        )
        assert doc["summary"]["total_items_shipped"] == total

    def test_most_utilized_warehouse(
        self, binary_run_outputs: dict
    ) -> None:
        """most_utilized_warehouse must have the highest utilization_pct."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        most = doc["summary"]["most_utilized_warehouse"]
        most_pct = doc["warehouse_utilization"][most]["utilization_pct"]
        for wh_id, util in doc["warehouse_utilization"].items():
            assert util["utilization_pct"] <= most_pct, (
                f"warehouse {wh_id} has higher util than {most}"
            )

    def test_least_utilized_warehouse(
        self, binary_run_outputs: dict
    ) -> None:
        """least_utilized_warehouse must have the lowest utilization_pct."""
        assert binary_run_outputs["returncode"] == 0
        doc = load_json(REPORT_PATH)
        least = doc["summary"]["least_utilized_warehouse"]
        least_pct = doc["warehouse_utilization"][least]["utilization_pct"]
        for wh_id, util in doc["warehouse_utilization"].items():
            assert util["utilization_pct"] >= least_pct, (
                f"warehouse {wh_id} has lower util than {least}"
            )


# ---------------------------------------------------------------------------
# TestDataIntegrity
# ---------------------------------------------------------------------------


class TestDataIntegrity:
    """Ensure the binary does not modify input data."""

    def test_data_dir_unchanged_after_run(
        self, binary_run_outputs: dict
    ) -> None:
        """All input files must be byte-identical after the binary runs."""
        assert binary_run_outputs["returncode"] == 0
        for path, expected in EXPECTED_INPUT_HASHES.items():
            assert path.exists(), f"input missing after run: {path}"
            actual = sha256_of(path)
            assert actual == expected, f"input {path} was modified"


# ---------------------------------------------------------------------------
# TestHidden — behavioral tests on synthetic datasets
# ---------------------------------------------------------------------------


def _run_binary_on(
    tmp_path: Path,
    warehouses: list[dict],
    order_batches: list[dict],
    routes_data: list[dict],
    config: dict,
    products: list[dict],
) -> dict[str, Any]:
    """Run the binary on a synthetic dataset and return parsed report."""
    data_dir = tmp_path / "data"
    wh_dir = data_dir / "warehouses"
    ord_dir = data_dir / "orders"
    rt_dir = data_dir / "routes"
    out_dir = tmp_path / "out"
    for d_path in (wh_dir, ord_dir, rt_dir, out_dir):
        d_path.mkdir(parents=True, exist_ok=True)

    for idx, wh in enumerate(warehouses):
        (wh_dir / f"wh_{idx}.json").write_text(
            json.dumps(wh), encoding="utf-8"
        )
    for idx, batch in enumerate(order_batches):
        (ord_dir / f"batch_{idx}.json").write_text(
            json.dumps(batch), encoding="utf-8"
        )
    (rt_dir / "routes.json").write_text(
        json.dumps({"routes": routes_data}), encoding="utf-8"
    )
    (data_dir / "config.json").write_text(
        json.dumps(config), encoding="utf-8"
    )
    (data_dir / "products.json").write_text(
        json.dumps({"products": products}), encoding="utf-8"
    )

    proc = subprocess.run(
        [str(BINARY_PATH), str(data_dir), str(out_dir)],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, (
        f"binary failed on hidden dataset: rc={proc.returncode} "
        f"stderr={proc.stderr!r}"
    )
    return json.loads((out_dir / "report.json").read_text(encoding="utf-8"))


_BASE_CONFIG = {
    "split_policy": "cheapest_first",
    "reserved_stock": [],
    "bulk_threshold": 100,
    "bulk_discount_pct": 15,
}

_BASE_PRODUCTS = [
    {"product_id": "PA", "name": "Product A", "unit_weight_kg": 1.0},
    {"product_id": "PB", "name": "Product B", "unit_weight_kg": 2.0},
]


class TestHidden:
    """Behavioral tests on synthetic datasets."""

    def test_hidden_single_order_single_warehouse(self, tmp_path: Path) -> None:
        """Simple case: one order from one warehouse, no split."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 50}
        ]}]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "PA", "quantity": 30,
             "priority": 1, "destination": "D1"}
        ]}]
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 5.0}]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        al = report["allocations"][0]
        assert al["status"] == "fulfilled"
        assert al["total_cost"] == 150.0
        assert len(al["shipments"]) == 1

    def test_hidden_split_across_two_warehouses(self, tmp_path: Path) -> None:
        """Order requires stock from two warehouses."""
        warehouses = [
            {"warehouse_id": "w1", "location": "X", "stock": [
                {"product_id": "PA", "quantity": 40}
            ]},
            {"warehouse_id": "w2", "location": "Y", "stock": [
                {"product_id": "PA", "quantity": 60}
            ]},
        ]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "PA", "quantity": 80,
             "priority": 1, "destination": "D1"}
        ]}]
        routes = [
            {"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 3.0},
            {"from_warehouse": "w2", "to_destination": "D1", "cost_per_unit": 4.0},
        ]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        al = report["allocations"][0]
        assert al["status"] == "fulfilled"
        assert len(al["shipments"]) == 2
        assert al["total_cost"] == round_two(40 * 3.0 + 40 * 4.0)

    def test_hidden_reserved_stock_blocks_allocation(self, tmp_path: Path) -> None:
        """Reserved stock reduces allocatable quantity from a warehouse."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 50}
        ]}]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "PA", "quantity": 20,
             "priority": 1, "destination": "D1"}
        ]}]
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 5.0}]
        config = dict(_BASE_CONFIG, reserved_stock=[
            {"warehouse_id": "w1", "product_id": "PA", "reserved_qty": 30}
        ])
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, config, _BASE_PRODUCTS
        )
        al = report["allocations"][0]
        assert al["status"] == "fulfilled"
        shipped = sum(sh["quantity"] for sh in al["shipments"])
        assert shipped == 20

    def test_hidden_reserved_stock_causes_partial(self, tmp_path: Path) -> None:
        """Reserved stock reduces available below order quantity."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 50}
        ]}]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "PA", "quantity": 40,
             "priority": 1, "destination": "D1"}
        ]}]
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 5.0}]
        config = dict(_BASE_CONFIG, reserved_stock=[
            {"warehouse_id": "w1", "product_id": "PA", "reserved_qty": 30}
        ])
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, config, _BASE_PRODUCTS
        )
        al = report["allocations"][0]
        assert al["status"] == "partial"
        shipped = sum(sh["quantity"] for sh in al["shipments"])
        assert shipped == 20

    def test_hidden_bulk_discount_on_large_order(self, tmp_path: Path) -> None:
        """Bulk discount reduces total cost for orders meeting threshold."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 200}
        ]}]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "PA", "quantity": 120,
             "priority": 1, "destination": "D1"}
        ]}]
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 10.0}]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        al = report["allocations"][0]
        assert al["bulk_discount_applied"] is True
        assert al["total_cost"] == round_two(120 * 10.0 * 0.85)

    def test_hidden_no_bulk_discount_below_threshold(self, tmp_path: Path) -> None:
        """No discount when order quantity is below threshold."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 200}
        ]}]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "PA", "quantity": 50,
             "priority": 1, "destination": "D1"}
        ]}]
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 10.0}]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        al = report["allocations"][0]
        assert al["bulk_discount_applied"] is False
        assert al["total_cost"] == 500.0

    def test_hidden_invalid_product_produces_violation(self, tmp_path: Path) -> None:
        """Order for a nonexistent product must produce a violation."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 50}
        ]}]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "BOGUS", "quantity": 10,
             "priority": 1, "destination": "D1"}
        ]}]
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 5.0}]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        assert len(report["violations"]) == 1
        assert report["violations"][0]["type"] == "invalid_product"
        assert report["allocations"][0]["status"] == "unfulfilled"

    def test_hidden_no_route_causes_unfulfilled(self, tmp_path: Path) -> None:
        """An order with no route to its destination is unfulfilled."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 50}
        ]}]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "PA", "quantity": 10,
             "priority": 1, "destination": "NOWHERE"}
        ]}]
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 5.0}]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        al = report["allocations"][0]
        assert al["status"] == "unfulfilled"

    def test_hidden_priority_ordering_affects_allocation(
        self, tmp_path: Path
    ) -> None:
        """Higher priority orders (lower number) get stock first."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 50}
        ]}]
        batches = [{"orders": [
            {"order_id": "LOW", "product_id": "PA", "quantity": 40,
             "priority": 5, "destination": "D1"},
            {"order_id": "HIGH", "product_id": "PA", "quantity": 40,
             "priority": 1, "destination": "D1"},
        ]}]
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 5.0}]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        alloc_map = {al["order_id"]: al for al in report["allocations"]}
        assert alloc_map["HIGH"]["status"] == "fulfilled"
        assert alloc_map["LOW"]["status"] == "partial"

    def test_hidden_determinism_two_runs(self, tmp_path: Path) -> None:
        """Two runs on identical input must produce byte-identical output."""
        out_a = tmp_path / "out_a"
        out_b = tmp_path / "out_b"
        out_a.mkdir()
        out_b.mkdir()
        for out in (out_a, out_b):
            proc = subprocess.run(
                [str(BINARY_PATH), str(DATA_DIR), str(out)],
                capture_output=True, text=True, timeout=120,
            )
            assert proc.returncode == 0
        a_bytes = (out_a / "report.json").read_bytes()
        b_bytes = (out_b / "report.json").read_bytes()
        assert a_bytes == b_bytes

    def test_hidden_empty_orders(self, tmp_path: Path) -> None:
        """An empty orders directory must produce an empty allocations array."""
        warehouses = [{"warehouse_id": "w1", "location": "X", "stock": [
            {"product_id": "PA", "quantity": 50}
        ]}]
        batches: list[dict] = []
        routes = [{"from_warehouse": "w1", "to_destination": "D1", "cost_per_unit": 5.0}]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        assert report["allocations"] == []
        assert report["summary"]["total_orders"] == 0

    def test_hidden_cheapest_route_preferred(self, tmp_path: Path) -> None:
        """Among two warehouses with equal stock, the cheaper route wins."""
        warehouses = [
            {"warehouse_id": "cheap", "location": "X", "stock": [
                {"product_id": "PA", "quantity": 100}
            ]},
            {"warehouse_id": "expensive", "location": "Y", "stock": [
                {"product_id": "PA", "quantity": 100}
            ]},
        ]
        batches = [{"orders": [
            {"order_id": "O1", "product_id": "PA", "quantity": 50,
             "priority": 1, "destination": "D1"}
        ]}]
        routes = [
            {"from_warehouse": "cheap", "to_destination": "D1", "cost_per_unit": 1.0},
            {"from_warehouse": "expensive", "to_destination": "D1", "cost_per_unit": 9.0},
        ]
        report = _run_binary_on(
            tmp_path, warehouses, batches, routes, _BASE_CONFIG, _BASE_PRODUCTS
        )
        al = report["allocations"][0]
        assert len(al["shipments"]) == 1
        assert al["shipments"][0]["warehouse_id"] == "cheap"


# ---------------------------------------------------------------------------
# TestMalformedInput
# ---------------------------------------------------------------------------


class TestMalformedInput:
    """Binary must exit non-zero on malformed inputs."""

    def _run_malformed(
        self, tmp_path: Path, **overrides: str | None
    ) -> subprocess.CompletedProcess:
        data_dir = tmp_path / "data"
        wh_dir = data_dir / "warehouses"
        ord_dir = data_dir / "orders"
        rt_dir = data_dir / "routes"
        out_dir = tmp_path / "out"
        for d_path in (wh_dir, ord_dir, rt_dir, out_dir):
            d_path.mkdir(parents=True, exist_ok=True)

        wh_text = overrides.get(
            "warehouse",
            json.dumps({
                "warehouse_id": "w1", "location": "X",
                "stock": [{"product_id": "PA", "quantity": 10}],
            }),
        )
        if wh_text is not None:
            (wh_dir / "wh_0.json").write_text(wh_text, encoding="utf-8")

        orders_text = overrides.get(
            "orders",
            json.dumps({"orders": []}),
        )
        if orders_text is not None:
            (ord_dir / "batch_0.json").write_text(orders_text, encoding="utf-8")

        routes_text = overrides.get(
            "routes",
            json.dumps({"routes": []}),
        )
        if routes_text is not None:
            (rt_dir / "routes.json").write_text(routes_text, encoding="utf-8")

        config_text = overrides.get(
            "config",
            json.dumps(_BASE_CONFIG),
        )
        if config_text is not None:
            (data_dir / "config.json").write_text(config_text, encoding="utf-8")

        products_text = overrides.get(
            "products",
            json.dumps({"products": _BASE_PRODUCTS}),
        )
        if products_text is not None:
            (data_dir / "products.json").write_text(products_text, encoding="utf-8")

        return subprocess.run(
            [str(BINARY_PATH), str(data_dir), str(out_dir)],
            capture_output=True, text=True, timeout=60,
        )

    def test_rejects_malformed_json(self, tmp_path: Path) -> None:
        """Malformed JSON syntax must cause non-zero exit."""
        proc = self._run_malformed(tmp_path, config="{not valid json,")
        assert proc.returncode != 0

    def test_rejects_missing_config(self, tmp_path: Path) -> None:
        """Missing config.json must cause non-zero exit."""
        proc = self._run_malformed(tmp_path, config=None)
        assert proc.returncode != 0

    def test_rejects_missing_products(self, tmp_path: Path) -> None:
        """Missing products.json must cause non-zero exit."""
        proc = self._run_malformed(tmp_path, products=None)
        assert proc.returncode != 0
