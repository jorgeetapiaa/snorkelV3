# Stock Ledger API

You have a Go REST API for a warehouse management system located at `/app`. It manages products with FIFO cost-layer tracking and volume-tier pricing, customer accounts with credit limits, and orders that move through a PENDING → CONFIRMED → FULFILLED lifecycle (CANCELLED is a terminal state reachable from PENDING or CONFIRMED). The server compiles and starts without errors, but contains multiple semantic bugs. Fix all of them so the test suite passes.

Build and run the server:
```bash
cd /app && go build -o server . && ./server
```

Run the tests:
```bash
uv run pytest /tests/test_outputs.py -v
```

The key invariants the tests enforce: product and customer creation return 201; so do order creation and restock. Confirm and fulfill return 200. All error responses use `"error"` as the JSON key. Not-found returns 404, invalid input returns 400, and state/business-rule violations return 409. Insufficient stock when placing an order is treated as invalid input and returns 400 (not 409), along with any per-item quantity violations. 409 is reserved for order state-machine violations (e.g. confirming a non-PENDING order, cancelling a FULFILLED or already-cancelled order) and credit-limit rejection on order creation. A volume-pricing tier activates when the ordered quantity meets or exceeds the tier's minimum quantity threshold. The credit check on order creation counts only PENDING and CONFIRMED orders toward used credit; fulfilled and cancelled orders do not consume credit. Confirming an order must not re-reserve stock already reserved at creation. A multi-item order that fails must roll back any partial reservations atomically, leaving available stock unchanged. Fulfilling an order decrements both `on_hand` and `reserved`; cancelling releases the reservation back to available stock; restocking increments `on_hand` and appends a new FIFO cost layer. Product responses include `on_hand`, `reserved`, and `available_quantity`; the low-stock endpoint returns products whose `available_quantity` is strictly less than their reorder threshold. Order responses include `total`, `cogs_total`, `status`, and an `items` array where each entry has `unit_price` and `cogs`. The credit summary at `GET /customers/{id}/credit` includes `customer_id`, `credit_limit`, `credit_used`, and `credit_available`. The cost-basis endpoint returns a `cost_layers` array of `{"quantity", "unit_cost"}` objects in oldest-first FIFO order. Pagination is 1-indexed: page 1 returns the first page of results.
