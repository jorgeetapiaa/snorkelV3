# Multi-Warehouse Inventory Allocation

## Overview

You are implementing an inventory allocation system that distributes products across multiple warehouses while optimizing costs and meeting operational constraints.

## Your Task

Create `/app/allocator.py` that reads scenario files from `/app/data/` and generates allocation outputs to `/app/output/`.

## Input Files

Three scenario pools are provided:

- `/app/data/scenarios_p1.jsonl` - Standard scenarios
- `/app/data/scenarios_p2.jsonl` - Constrained scenarios
- `/app/data/scenarios_p3.jsonl` - Edge case scenarios

Each line is a JSON object representing one allocation scenario. Study the data schema by examining the files.

Warehouse metadata is in `/app/data/warehouses.json`.

## Output Requirements

Generate three output files:

- `/app/output/allocation_p1.jsonl`
- `/app/output/allocation_p2.jsonl`
- `/app/output/allocation_p3.jsonl`

Each output line corresponds to the input scenario at the same line number.

## Allocation Rules

The allocator must respect operational constraints encoded in the data. Products have attributes that restrict which warehouses can store them. Warehouses have capacity limits and cost structures.

Your allocation must:

1. Conserve total inventory (allocations sum to product's total_inventory)
2. Respect warehouse capacity limits
3. Honor product-warehouse compatibility requirements
4. Optimize for cost efficiency while maintaining service levels

## Output Schema

Each output line must be a JSON object with:

- `scenario_id`: Matching the input scenario
- `allocations`: Array of `{warehouse_id, product_id, quantity}` objects
- `metrics`: Object containing cost and performance metrics (see Metrics Calculation below)
- `feasible`: Boolean indicating whether a valid allocation exists

## Metrics Calculation

The `metrics` object must contain these fields calculated as follows:

- `total_storage_cost`: Sum of `quantity × storage_cost_per_unit` for each allocation, where `storage_cost_per_unit` comes from the warehouse metadata
- `total_handling_cost`: Sum of `quantity × handling_cost_per_unit` for each allocation, where `handling_cost_per_unit` comes from the warehouse metadata
- `fulfillment_rate`: A value between 0 and 1 representing the proportion of inventory successfully allocated
- `balance_index`: A value between 0 and 1 representing how evenly inventory is distributed across warehouses

## Formatting

- Allocations sorted by `warehouse_id` then `product_id` (lexicographic ascending)
- All monetary metrics to 2 decimal places
- Rates and indices to 4 decimal places
- Zero-quantity allocations should be omitted

## Infeasible Scenarios

Some scenarios may have no valid allocation due to constraint violations. For these, output:

- `allocations`: empty array
- `metrics`: all values set to `null`
- `feasible`: `false`

Feasible scenarios should include `feasible: true`.

## Zero Inventory Scenarios

A scenario where all products have zero `total_inventory` is considered feasible. Output:

- `allocations`: empty array (nothing to allocate)
- `metrics`: computed values (costs will be 0.00, rates should be valid values between 0 and 1)
- `feasible`: `true`

## Execution

```bash
python /app/allocator.py
```
