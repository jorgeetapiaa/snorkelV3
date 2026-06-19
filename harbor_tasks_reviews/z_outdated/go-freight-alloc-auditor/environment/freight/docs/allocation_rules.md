# Freight allocation rules

Read `<data_dir>/config.json`, `<data_dir>/products.json`, all JSON files under `<data_dir>/warehouses/`, `<data_dir>/orders/`, and `<data_dir>/routes/`. Write `<output_dir>/report.json`.

## Order processing

Merge every order batch, then sort globally by ascending `priority`, then ascending `order_id`. Process in that order.

## Stock and routes

Per warehouse `W` and product `P`, allocatable quantity is:

`on_hand(W,P) - reserved(W,P) - already_allocated(W,P)`

`on_hand` comes from the warehouse stock entry. `reserved` sums every matching `reserved_stock` row in config. `already_allocated` is cumulative across earlier orders.

Merge every route file. When multiple records share the same `(from_warehouse, to_destination)`, use the **minimum** `cost_per_unit`.

Among warehouses with positive allocatable stock and a route to the order destination, allocate in ascending `cost_per_unit`, breaking ties by ascending `warehouse_id`. Split across warehouses when one cannot supply the full remaining quantity.

## Pricing and status

`bulk_discount_applied` is true when the order's **requested** `quantity` is greater than or equal to `bulk_threshold`, even if the order ends `partial`. When true, multiply the shipment subtotal by `(1 - bulk_discount_pct / 100)` and round `total_cost` to two decimals (half away from zero).

Status is `fulfilled` when nothing remains to ship, `partial` when some units ship, `unfulfilled` when none ship.

Unknown `product_id` values produce one `violations` row (`type` `invalid_product`, `details` exactly `product not found in catalog`) and an `allocations` row with `status` `unfulfilled`, empty `shipments`, and `total_cost` 0.

## Warehouse utilization

`initial_stock` is the raw sum of all stock quantities in that warehouse file (do not subtract reserved). `allocated` is total units shipped from that warehouse. `remaining` is `initial_stock - allocated`. `utilization_pct` is `round(allocated / initial_stock * 100, 2)`, or 0 when `initial_stock` is 0.

`most_utilized_warehouse` / `least_utilized_warehouse` use highest / lowest `utilization_pct`, breaking ties by lexicographically smallest `warehouse_id`.

## Output sorting

`allocations` sorted by `order_id`; each `shipments` array sorted by `warehouse_id`. `violations` sorted by `order_id`. Canonical JSON: UTF-8, ASCII-only, two-space indent, sorted keys at every depth, trailing newline.
