#!/usr/bin/env python3
"""
Warehouse Allocation Optimizer - Oracle Solution

Key implementation details:
1. Perishable products require temperature_controlled warehouses
2. Products have required_zones that must be covered
3. Capacity limits with optional overrides per scenario
4. min_per_warehouse constraints spread inventory
5. priority_zone gets preferential allocation
6. Cost = storage + handling per unit allocated
7. fulfillment_rate = weighted coverage of demand zones
8. balance_index = evenness of distribution (1 - normalized std dev)
9. Infeasible if constraints can't be satisfied
"""

import json
import os


def load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path: str) -> list:
    results = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                results.append(json.loads(line))
    return results


def save_jsonl(path: str, data: list):
    with open(path, "w", encoding="utf-8") as f:
        for item in data:
            f.write(json.dumps(item, separators=(",", ":")) + "\n")


def get_compatible_warehouses(product: dict, warehouses: list, capacity_overrides: dict) -> list:
    """Get warehouses compatible with product constraints."""
    compatible = []
    required_zones = set(product.get("required_zones", []))
    is_perishable = product.get("perishable", False)
    
    for wh in warehouses:
        # Check zone compatibility
        if wh["zone"] not in required_zones:
            continue
        
        # Perishable products need temperature control
        if is_perishable and not wh.get("temperature_controlled", False):
            continue
        
        # Get effective capacity
        effective_cap = capacity_overrides.get(wh["id"], wh["capacity"])
        if effective_cap <= 0:
            continue
        
        compatible.append(wh)
    
    return compatible


def calculate_warehouse_score(wh: dict, product: dict, remaining_capacity: dict) -> float:
    """Score warehouse for allocation priority (lower is better)."""
    # Base cost
    total_cost = wh["storage_cost_per_unit"] + wh["handling_cost_per_unit"]
    
    # Priority bonus (priority 1 = best)
    priority_penalty = wh.get("priority_level", 2) * 0.01
    
    # Demand weight bonus - prefer warehouses in high-demand zones
    demand_weights = product.get("demand_weights", {})
    demand_bonus = 1 - demand_weights.get(wh["zone"], 0)
    
    # Priority zone override
    priority_zone = product.get("priority_zone")
    if priority_zone and wh["zone"] == priority_zone:
        demand_bonus = -0.5  # Strong preference
    
    # Capacity utilization - prefer warehouses with more room
    cap = remaining_capacity.get(wh["id"], wh["capacity"])
    cap_penalty = 0 if cap > 100 else 0.1
    
    return total_cost + priority_penalty + demand_bonus * 0.05 + cap_penalty


def allocate_product(product: dict, warehouses: list, capacity_overrides: dict, 
                     remaining_capacity: dict) -> tuple[list, bool]:
    """Allocate a single product across compatible warehouses."""
    total_inventory = product["total_inventory"]
    
    if total_inventory == 0:
        return [], True  # Nothing to allocate
    
    compatible = get_compatible_warehouses(product, warehouses, capacity_overrides)
    
    if not compatible:
        return [], False  # Infeasible - no compatible warehouses
    
    # Check total compatible capacity
    total_compatible_cap = sum(
        remaining_capacity.get(wh["id"], capacity_overrides.get(wh["id"], wh["capacity"]))
        for wh in compatible
    )
    
    if total_compatible_cap < total_inventory:
        return [], False  # Infeasible - not enough capacity
    
    # Sort by score (lower is better)
    compatible.sort(key=lambda wh: calculate_warehouse_score(wh, product, remaining_capacity))
    
    allocations = []
    remaining_inventory = total_inventory
    min_per_wh = product.get("min_per_warehouse", 0)
    
    # First pass: ensure min_per_warehouse if specified
    if min_per_wh > 0:
        for wh in compatible:
            if remaining_inventory <= 0:
                break
            
            cap = remaining_capacity.get(wh["id"], capacity_overrides.get(wh["id"], wh["capacity"]))
            alloc = min(min_per_wh, cap, remaining_inventory)
            
            if alloc > 0:
                allocations.append({
                    "warehouse_id": wh["id"],
                    "product_id": product["id"],
                    "quantity": alloc
                })
                remaining_capacity[wh["id"]] = cap - alloc
                remaining_inventory -= alloc
    
    # Second pass: distribute remaining by score priority
    for wh in compatible:
        if remaining_inventory <= 0:
            break
        
        cap = remaining_capacity.get(wh["id"], capacity_overrides.get(wh["id"], wh["capacity"]))
        alloc = min(cap, remaining_inventory)
        
        if alloc > 0:
            # Check if we already allocated to this warehouse
            existing = next((a for a in allocations if a["warehouse_id"] == wh["id"] 
                           and a["product_id"] == product["id"]), None)
            if existing:
                existing["quantity"] += alloc
            else:
                allocations.append({
                    "warehouse_id": wh["id"],
                    "product_id": product["id"],
                    "quantity": alloc
                })
            remaining_capacity[wh["id"]] = cap - alloc
            remaining_inventory -= alloc
    
    if remaining_inventory > 0:
        return [], False  # Couldn't allocate everything
    
    return allocations, True


def calculate_metrics(allocations: list, products: list, warehouses: list) -> dict:
    """Calculate cost and performance metrics."""
    wh_lookup = {wh["id"]: wh for wh in warehouses}
    
    total_storage_cost = 0.0
    total_handling_cost = 0.0
    
    for alloc in allocations:
        wh = wh_lookup[alloc["warehouse_id"]]
        qty = alloc["quantity"]
        total_storage_cost += qty * wh["storage_cost_per_unit"]
        total_handling_cost += qty * wh["handling_cost_per_unit"]
    
    # Fulfillment rate: weighted zone coverage
    total_demand_fulfilled = 0.0
    total_demand = 0.0
    
    for product in products:
        demand_weights = product.get("demand_weights", {})
        total_inv = product["total_inventory"]
        
        # Get allocations for this product by zone
        zone_allocations = {}
        for alloc in allocations:
            if alloc["product_id"] == product["id"]:
                wh = wh_lookup[alloc["warehouse_id"]]
                zone = wh["zone"]
                zone_allocations[zone] = zone_allocations.get(zone, 0) + alloc["quantity"]
        
        for zone, weight in demand_weights.items():
            zone_demand = total_inv * weight
            total_demand += zone_demand
            zone_alloc = zone_allocations.get(zone, 0)
            total_demand_fulfilled += min(zone_alloc, zone_demand)
    
    fulfillment_rate = total_demand_fulfilled / total_demand if total_demand > 0 else 1.0
    
    # Balance index: 1 - normalized standard deviation of allocations
    if len(allocations) <= 1:
        balance_index = 1.0
    else:
        quantities = [a["quantity"] for a in allocations]
        mean_qty = sum(quantities) / len(quantities)
        if mean_qty == 0:
            balance_index = 1.0
        else:
            variance = sum((q - mean_qty) ** 2 for q in quantities) / len(quantities)
            std_dev = variance ** 0.5
            normalized_std = std_dev / mean_qty
            balance_index = max(0, 1 - normalized_std)
    
    return {
        "total_storage_cost": round(total_storage_cost, 2),
        "total_handling_cost": round(total_handling_cost, 2),
        "fulfillment_rate": round(fulfillment_rate, 4),
        "balance_index": round(balance_index, 4)
    }


def process_scenario(scenario: dict, warehouses: list) -> dict:
    """Process a single allocation scenario."""
    scenario_id = scenario["scenario_id"]
    products = scenario.get("products", [])
    capacity_overrides = scenario.get("capacity_overrides", {})
    
    # Initialize remaining capacity
    remaining_capacity = {}
    for wh in warehouses:
        remaining_capacity[wh["id"]] = capacity_overrides.get(wh["id"], wh["capacity"])
    
    all_allocations = []
    feasible = True
    
    for product in products:
        allocs, success = allocate_product(product, warehouses, capacity_overrides, remaining_capacity)
        if not success:
            feasible = False
            break
        all_allocations.extend(allocs)
    
    if not feasible:
        return {
            "scenario_id": scenario_id,
            "feasible": False,
            "allocations": [],
            "metrics": {
                "total_storage_cost": None,
                "total_handling_cost": None,
                "fulfillment_rate": None,
                "balance_index": None
            }
        }
    
    # Sort allocations: warehouse_id then product_id (lexicographic)
    all_allocations.sort(key=lambda a: (a["warehouse_id"], a["product_id"]))
    
    # Remove zero-quantity allocations
    all_allocations = [a for a in all_allocations if a["quantity"] > 0]
    
    metrics = calculate_metrics(all_allocations, products, warehouses)
    
    return {
        "scenario_id": scenario_id,
        "feasible": True,
        "allocations": all_allocations,
        "metrics": metrics
    }


def main():
    # Load warehouses
    warehouses = load_json("/app/data/warehouses.json")["warehouses"]
    
    # Process each pool
    for pool in ["p1", "p2", "p3"]:
        input_path = f"/app/data/scenarios_{pool}.jsonl"
        output_path = f"/app/output/allocation_{pool}.jsonl"
        
        scenarios = load_jsonl(input_path)
        results = []
        
        for scenario in scenarios:
            result = process_scenario(scenario, warehouses)
            results.append(result)
        
        # Ensure output directory exists
        os.makedirs("/app/output", exist_ok=True)
        save_jsonl(output_path, results)
        
        print(f"Processed {len(scenarios)} scenarios from {pool}")


if __name__ == "__main__":
    main()
