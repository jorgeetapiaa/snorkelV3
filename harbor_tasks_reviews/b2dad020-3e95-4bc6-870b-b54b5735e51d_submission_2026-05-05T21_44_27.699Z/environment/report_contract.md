Sales Report Contract

Validation:
- Trim order_id, region, and product. Reject rows when the first matching condition applies in this order: missing_order_id, bad_date, missing_region, missing_product, bad_quantity, bad_unit_price, bad_discount, duplicate_order_id.
- Dates must be valid YYYY-MM-DD values. Quantity must be a positive integer. Unit price must be positive. Discount percent must be between 0 and 100. Duplicate order_id only applies to rows accepted earlier in the run.
- CSV line numbers are 1-based with the header on line 1.

Accepted-order fields:
source_line, order_id, order_date, month, region, product, quantity, unit_price, discount_pct, gross_revenue, net_revenue, tax_rate_pct, tax_amount, total_with_tax, receipt_id.

SQLite:
- clean_orders has the accepted-order fields.
- rejected_orders has line, order_id, reason.
- api_receipts has order_id, receipt_id, request_json, response_json.

Output files:
- clean_orders.jsonl: one accepted-order JSON object per accepted row, in input order.
- rejected_rows.csv: columns line, order_id, reason.
- regional_monthly.csv: sorted by month then region, with columns month, region, orders, units, gross_revenue, net_revenue, tax_amount, total_with_tax, avg_discount_pct. The avg_discount_pct value is weighted by gross_revenue.
- product_summary.json: two-space pretty JSON array sorted by total_with_tax descending, then product name. Fields are product, orders, units, gross_revenue, net_revenue, tax_amount, total_with_tax, avg_net_revenue_per_unit.
- tax_audit.json: two-space pretty JSON object with overall, tax_by_region, and top_product. overall has orders, rejected_rows, total_net_revenue, total_tax, total_with_tax. tax_by_region is sorted by month then region and has month, region, tax_rate_pct, net_revenue, tax_amount. top_product is the product-name string for the first product in product_summary.json, or JSON null when no rows are accepted.
- run.log: one line exactly in the format processed=N valid=N rejected=N receipts=N.
