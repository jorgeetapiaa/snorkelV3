"""Tests for warehouse allocation task."""

import json
import os

OUTPUT_DIR = "/app/output"
DATA_DIR = "/app/data"


def load_jsonl(path: str) -> list:
    """Load JSONL file."""
    results = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                results.append(json.loads(line))
    return results


def load_json(path: str):
    """Load JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


class TestOutputFilesExist:
    """All required output files must exist."""

    def test_allocation_p1_exists(self):
        """allocation_p1.jsonl must exist."""
        path = f"{OUTPUT_DIR}/allocation_p1.jsonl"
        assert os.path.exists(path), f"{path} does not exist"

    def test_allocation_p2_exists(self):
        """allocation_p2.jsonl must exist."""
        path = f"{OUTPUT_DIR}/allocation_p2.jsonl"
        assert os.path.exists(path), f"{path} does not exist"

    def test_allocation_p3_exists(self):
        """allocation_p3.jsonl must exist."""
        path = f"{OUTPUT_DIR}/allocation_p3.jsonl"
        assert os.path.exists(path), f"{path} does not exist"


class TestLineCountsMatch:
    """Output line counts must match input scenarios."""

    def test_p1_line_count(self):
        """allocation_p1.jsonl must have same line count as scenarios_p1.jsonl."""
        input_data = load_jsonl(f"{DATA_DIR}/scenarios_p1.jsonl")
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p1.jsonl")
        assert len(output_data) == len(input_data), \
            f"Expected {len(input_data)} lines in p1, got {len(output_data)}"

    def test_p2_line_count(self):
        """allocation_p2.jsonl must have same line count as scenarios_p2.jsonl."""
        input_data = load_jsonl(f"{DATA_DIR}/scenarios_p2.jsonl")
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p2.jsonl")
        assert len(output_data) == len(input_data), \
            f"Expected {len(input_data)} lines in p2, got {len(output_data)}"

    def test_p3_line_count(self):
        """allocation_p3.jsonl must have same line count as scenarios_p3.jsonl."""
        input_data = load_jsonl(f"{DATA_DIR}/scenarios_p3.jsonl")
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p3.jsonl")
        assert len(output_data) == len(input_data), \
            f"Expected {len(input_data)} lines in p3, got {len(output_data)}"


class TestOutputStructure:
    """Output JSON structure must be correct."""

    def test_required_fields_present(self):
        """Each output must have scenario_id, feasible, allocations, metrics."""
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            for item in output_data:
                assert "scenario_id" in item, f"Missing scenario_id in {pool}"
                assert "feasible" in item, f"Missing feasible in {pool}"
                assert "allocations" in item, f"Missing allocations in {pool}"
                assert "metrics" in item, f"Missing metrics in {pool}"

    def test_metrics_fields_present(self):
        """Metrics must have all required fields."""
        required_metrics = ["total_storage_cost", "total_handling_cost", 
                          "fulfillment_rate", "balance_index"]
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            for item in output_data:
                for metric in required_metrics:
                    assert metric in item["metrics"], \
                        f"Missing metric {metric} in {pool} scenario {item['scenario_id']}"


class TestInventoryConservation:
    """Total inventory must be conserved for each product."""

    def test_p1_inventory_conservation(self):
        """All p1 scenarios must conserve total inventory."""
        input_data = load_jsonl(f"{DATA_DIR}/scenarios_p1.jsonl")
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p1.jsonl")
        
        for inp, out in zip(input_data, output_data):
            if not out["feasible"]:
                continue
            
            for product in inp["products"]:
                prod_id = product["id"]
                expected_total = product["total_inventory"]
                
                actual_total = sum(
                    a["quantity"] for a in out["allocations"]
                    if a["product_id"] == prod_id
                )
                
                assert actual_total == expected_total, \
                    f"Inventory mismatch for {prod_id} in {inp['scenario_id']}: " \
                    f"expected {expected_total}, got {actual_total}"

    def test_p2_inventory_conservation(self):
        """All feasible p2 scenarios must conserve total inventory."""
        input_data = load_jsonl(f"{DATA_DIR}/scenarios_p2.jsonl")
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p2.jsonl")
        
        for inp, out in zip(input_data, output_data):
            if not out["feasible"]:
                continue
            
            for product in inp["products"]:
                prod_id = product["id"]
                expected_total = product["total_inventory"]
                
                actual_total = sum(
                    a["quantity"] for a in out["allocations"]
                    if a["product_id"] == prod_id
                )
                
                assert actual_total == expected_total, \
                    f"Inventory mismatch for {prod_id} in {inp['scenario_id']}: " \
                    f"expected {expected_total}, got {actual_total}"


class TestCapacityConstraints:
    """Warehouse capacity limits must not be exceeded."""

    def test_capacity_not_exceeded(self):
        """No warehouse should exceed its capacity."""
        warehouses = load_json(f"{DATA_DIR}/warehouses.json")["warehouses"]
        wh_capacity = {wh["id"]: wh["capacity"] for wh in warehouses}
        
        for pool in ["p1", "p2", "p3"]:
            input_data = load_jsonl(f"{DATA_DIR}/scenarios_{pool}.jsonl")
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for inp, out in zip(input_data, output_data):
                if not out["feasible"]:
                    continue
                
                # Get capacity overrides if any
                overrides = inp.get("capacity_overrides", {})
                effective_cap = {**wh_capacity, **overrides}
                
                # Sum allocations per warehouse
                wh_totals = {}
                for alloc in out["allocations"]:
                    wh_id = alloc["warehouse_id"]
                    wh_totals[wh_id] = wh_totals.get(wh_id, 0) + alloc["quantity"]
                
                for wh_id, total in wh_totals.items():
                    cap = effective_cap.get(wh_id, 0)
                    assert total <= cap, \
                        f"Capacity exceeded at {wh_id} in {inp['scenario_id']}: " \
                        f"allocated {total}, capacity {cap}"


class TestPerishableConstraints:
    """Perishable products must only go to temperature-controlled warehouses."""

    def test_perishables_in_temp_controlled(self):
        """Perishable products must be in temperature-controlled warehouses only."""
        warehouses = load_json(f"{DATA_DIR}/warehouses.json")["warehouses"]
        temp_controlled = {wh["id"] for wh in warehouses if wh.get("temperature_controlled")}
        
        for pool in ["p1", "p2", "p3"]:
            input_data = load_jsonl(f"{DATA_DIR}/scenarios_{pool}.jsonl")
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for inp, out in zip(input_data, output_data):
                if not out["feasible"]:
                    continue
                
                perishable_products = {p["id"] for p in inp["products"] if p.get("perishable")}
                
                for alloc in out["allocations"]:
                    if alloc["product_id"] in perishable_products:
                        assert alloc["warehouse_id"] in temp_controlled, \
                            f"Perishable {alloc['product_id']} allocated to non-temp-controlled " \
                            f"{alloc['warehouse_id']} in {inp['scenario_id']}"


class TestZoneConstraints:
    """Products must only be allocated to warehouses in required zones."""

    def test_zone_requirements(self):
        """Allocations must respect required_zones constraints."""
        warehouses = load_json(f"{DATA_DIR}/warehouses.json")["warehouses"]
        wh_zones = {wh["id"]: wh["zone"] for wh in warehouses}
        
        for pool in ["p1", "p2", "p3"]:
            input_data = load_jsonl(f"{DATA_DIR}/scenarios_{pool}.jsonl")
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for inp, out in zip(input_data, output_data):
                if not out["feasible"]:
                    continue
                
                product_zones = {p["id"]: set(p.get("required_zones", [])) for p in inp["products"]}
                
                for alloc in out["allocations"]:
                    prod_id = alloc["product_id"]
                    wh_id = alloc["warehouse_id"]
                    wh_zone = wh_zones.get(wh_id)
                    required = product_zones.get(prod_id, set())
                    
                    assert wh_zone in required, \
                        f"Product {prod_id} allocated to {wh_id} (zone {wh_zone}) " \
                        f"but requires zones {required} in {inp['scenario_id']}"


class TestAllocationSorting:
    """Allocations must be sorted by warehouse_id then product_id."""

    def test_lexicographic_sorting(self):
        """Allocations must be sorted lexicographically."""
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for item in output_data:
                if not item["feasible"]:
                    continue
                
                allocations = item["allocations"]
                sorted_allocs = sorted(allocations, 
                                       key=lambda a: (a["warehouse_id"], a["product_id"]))
                
                for i, (actual, expected) in enumerate(zip(allocations, sorted_allocs)):
                    assert actual == expected, \
                        f"Allocation {i} not sorted correctly in {item['scenario_id']}: " \
                        f"got {actual}, expected {expected}"


class TestMetricPrecision:
    """Metrics must have correct decimal precision."""

    def test_cost_precision(self):
        """Cost metrics must have 2 decimal places."""
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for item in output_data:
                if not item["feasible"]:
                    continue
                
                metrics = item["metrics"]
                for cost_field in ["total_storage_cost", "total_handling_cost"]:
                    value = metrics[cost_field]
                    # Check it's a valid 2-decimal value
                    rounded = round(value, 2)
                    assert value == rounded, \
                        f"{cost_field} has wrong precision in {item['scenario_id']}: {value}"

    def test_rate_precision(self):
        """Rate metrics must have 4 decimal places."""
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for item in output_data:
                if not item["feasible"]:
                    continue
                
                metrics = item["metrics"]
                for rate_field in ["fulfillment_rate", "balance_index"]:
                    value = metrics[rate_field]
                    rounded = round(value, 4)
                    assert value == rounded, \
                        f"{rate_field} has wrong precision in {item['scenario_id']}: {value}"


class TestInfeasibleScenarios:
    """Infeasible scenarios must be handled correctly."""

    def test_s202_infeasible(self):
        """S202 has 50000 units but only ~5000 temp-controlled capacity in east."""
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p3.jsonl")
        
        # Find S202
        s202 = next((o for o in output_data if o["scenario_id"] == "S202"), None)
        assert s202 is not None, "S202 not found in output"
        assert s202["feasible"] is False, \
            "S202 should be infeasible (50000 units, insufficient temp-controlled capacity)"

    def test_s203_infeasible(self):
        """S203 has zero capacity override for the only compatible warehouse."""
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p3.jsonl")
        
        # Find S203
        s203 = next((o for o in output_data if o["scenario_id"] == "S203"), None)
        assert s203 is not None, "S203 not found in output"
        assert s203["feasible"] is False, \
            "S203 should be infeasible (WH-EAST-01 capacity overridden to 0)"

    def test_infeasible_metrics_null(self):
        """Infeasible scenarios must have null metrics."""
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for item in output_data:
                if not item["feasible"]:
                    metrics = item["metrics"]
                    for key, value in metrics.items():
                        assert value is None, \
                            f"Infeasible {item['scenario_id']} has non-null {key}: {value}"


class TestZeroInventory:
    """Zero inventory scenarios must be handled correctly."""

    def test_s201_zero_inventory(self):
        """S201 has zero inventory - should be feasible with empty allocations."""
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p3.jsonl")
        
        s201 = next((o for o in output_data if o["scenario_id"] == "S201"), None)
        assert s201 is not None, "S201 not found in output"
        assert s201["feasible"] is True, "S201 with zero inventory should be feasible"
        assert len(s201["allocations"]) == 0, \
            "S201 with zero inventory should have no allocations"


class TestNoZeroQuantityAllocations:
    """Zero-quantity allocations should be omitted."""

    def test_no_zero_quantities(self):
        """All allocations must have quantity > 0."""
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for item in output_data:
                if not item["feasible"]:
                    continue
                
                for alloc in item["allocations"]:
                    assert alloc["quantity"] > 0, \
                        f"Zero-quantity allocation in {item['scenario_id']}: {alloc}"


class TestCostCalculation:
    """Cost metrics must be correctly calculated."""

    def test_storage_cost_calculation(self):
        """Storage cost must equal sum(quantity * storage_cost_per_unit)."""
        warehouses = load_json(f"{DATA_DIR}/warehouses.json")["warehouses"]
        wh_storage_cost = {wh["id"]: wh["storage_cost_per_unit"] for wh in warehouses}
        
        # Test just p1 to keep test focused
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p1.jsonl")
        
        for item in output_data:
            if not item["feasible"]:
                continue
            
            expected_cost = sum(
                alloc["quantity"] * wh_storage_cost[alloc["warehouse_id"]]
                for alloc in item["allocations"]
            )
            expected_cost = round(expected_cost, 2)
            
            actual_cost = item["metrics"]["total_storage_cost"]
            assert actual_cost == expected_cost, \
                f"Storage cost mismatch in {item['scenario_id']}: " \
                f"expected {expected_cost}, got {actual_cost}"

    def test_handling_cost_calculation(self):
        """Handling cost must equal sum(quantity * handling_cost_per_unit)."""
        warehouses = load_json(f"{DATA_DIR}/warehouses.json")["warehouses"]
        wh_handling_cost = {wh["id"]: wh["handling_cost_per_unit"] for wh in warehouses}
        
        output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_p1.jsonl")
        
        for item in output_data:
            if not item["feasible"]:
                continue
            
            expected_cost = sum(
                alloc["quantity"] * wh_handling_cost[alloc["warehouse_id"]]
                for alloc in item["allocations"]
            )
            expected_cost = round(expected_cost, 2)
            
            actual_cost = item["metrics"]["total_handling_cost"]
            assert actual_cost == expected_cost, \
                f"Handling cost mismatch in {item['scenario_id']}: " \
                f"expected {expected_cost}, got {actual_cost}"


class TestFulfillmentRate:
    """Fulfillment rate must be plausible."""

    def test_fulfillment_rate_bounds(self):
        """Fulfillment rate must be between 0 and 1."""
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for item in output_data:
                if not item["feasible"]:
                    continue
                
                rate = item["metrics"]["fulfillment_rate"]
                assert 0 <= rate <= 1, \
                    f"Fulfillment rate out of bounds in {item['scenario_id']}: {rate}"

    def test_balance_index_bounds(self):
        """Balance index must be between 0 and 1."""
        for pool in ["p1", "p2", "p3"]:
            output_data = load_jsonl(f"{OUTPUT_DIR}/allocation_{pool}.jsonl")
            
            for item in output_data:
                if not item["feasible"]:
                    continue
                
                idx = item["metrics"]["balance_index"]
                assert 0 <= idx <= 1, \
                    f"Balance index out of bounds in {item['scenario_id']}: {idx}"
