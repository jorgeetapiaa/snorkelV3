"""
Comprehensive test suite for the Stock Ledger API (expanded edition).

Tests cover:
  - HTTP status codes for all creation and action endpoints
  - Error response JSON format
  - 404 / 409 mapping
  - Pagination (1-indexed)
  - Low-stock strict threshold
  - Volume pricing tier boundary
  - Order total arithmetic
  - Restock on_hand update
  - FIFO layer ordering and consumption
  - COGS arithmetic and cogs_total
  - Credit limit enforcement (order creation)
  - Credit summary (only PENDING/CONFIRMED orders)
  - Reservation atomicity
  - Double-reservation on confirm
  - Stock decrement on fulfill
  - Reservation release on fulfill and cancel
  - Cancel terminal-state guard (fulfilled + cancelled)
  - Zero / negative quantity validation
  - Customer validation on order creation
"""

import uuid
import pytest
import requests

BASE_URL = "http://localhost:8080"


# ─── Helpers ─────────────────────────────────────────────────────────────────

def make_sku():
    return f"SKU-{uuid.uuid4().hex[:10].upper()}"


def create_product(**kwargs):
    """POST /products — returns the raw Response object."""
    data = {
        "sku": make_sku(),
        "name": "Test Product",
        "price": 10.00,
        "on_hand": 100,
        "unit_cost": 5.00,
        "reorder_threshold": 5,
        **kwargs,
    }
    return requests.post(f"{BASE_URL}/products", json=data)


def create_customer(**kwargs):
    """POST /customers — returns the raw Response object."""
    data = {
        "name": "Test Customer",
        "email": f"test-{uuid.uuid4().hex[:6]}@example.com",
        "credit_limit": 10000.00,
        **kwargs,
    }
    return requests.post(f"{BASE_URL}/customers", json=data)


def place_order(customer_id, product_id, qty):
    """POST /orders — returns the raw Response object."""
    return requests.post(f"{BASE_URL}/orders", json={
        "customer_id": customer_id,
        "items": [{"product_id": product_id, "quantity": qty}],
    })


def confirm_order(order_id):
    return requests.post(f"{BASE_URL}/orders/{order_id}/confirm")


def fulfill_order(order_id):
    return requests.post(f"{BASE_URL}/orders/{order_id}/fulfill")


def cancel_order(order_id):
    return requests.post(f"{BASE_URL}/orders/{order_id}/cancel")


def create_confirmed_order(customer_id, product_id, qty):
    """Helper: place + confirm. Returns the confirmed order dict."""
    r = place_order(customer_id, product_id, qty)
    assert r.status_code == 201, f"Expected 201 placing order, got {r.status_code}: {r.text}"
    oid = r.json()["id"]
    rc = confirm_order(oid)
    assert rc.status_code == 200, f"Expected 200 confirming order, got {rc.status_code}: {rc.text}"
    return rc.json()


def restock(product_id, qty, unit_cost):
    """POST /products/{id}/restock — returns the raw Response object."""
    return requests.post(f"{BASE_URL}/products/{product_id}/restock",
                         json={"quantity": qty, "unit_cost": unit_cost})


def get_product(product_id):
    return requests.get(f"{BASE_URL}/products/{product_id}").json()


def get_cost_basis(product_id):
    r = requests.get(f"{BASE_URL}/products/{product_id}/cost-basis")
    return r.json()["cost_layers"]


# ─── 1. HTTP Status Codes ─────────────────────────────────────────────────────

class TestProductCreationStatus:
    def test_create_product_returns_201(self):
        """POST /products must return 201 Created."""
        r = create_product()
        assert r.status_code == 201, (
            f"POST /products must return 201 Created, got {r.status_code}"
        )

    def test_create_product_invalid_returns_400(self):
        """POST /products with missing required fields must return 400."""
        r = requests.post(f"{BASE_URL}/products", json={"sku": "", "name": ""})
        assert r.status_code == 400, (
            f"POST /products with empty sku/name must return 400, got {r.status_code}"
        )

    def test_create_product_zero_price_returns_400(self):
        """POST /products with price=0 must return 400."""
        r = requests.post(f"{BASE_URL}/products",
                          json={"sku": make_sku(), "name": "X", "price": 0})
        assert r.status_code == 400


class TestCustomerCreationStatus:
    def test_create_customer_returns_201(self):
        """POST /customers must return 201 Created."""
        r = create_customer()
        assert r.status_code == 201, (
            f"POST /customers must return 201 Created, got {r.status_code}"
        )

    def test_create_customer_missing_fields_returns_400(self):
        """POST /customers with missing name/email must return 400."""
        r = requests.post(f"{BASE_URL}/customers",
                          json={"credit_limit": 100.00})
        assert r.status_code == 400, (
            f"POST /customers with missing name/email must return 400, got {r.status_code}"
        )


class TestOrderCreationStatus:
    def test_create_order_returns_201(self):
        """POST /orders must return 201 Created."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        r = place_order(c["id"], p["id"], 1)
        assert r.status_code == 201, (
            f"POST /orders must return 201 Created, got {r.status_code}"
        )

    def test_create_order_invalid_customer_returns_404(self):
        """POST /orders with nonexistent customer must return 404."""
        p = create_product(on_hand=10).json()
        r = requests.post(f"{BASE_URL}/orders", json={
            "customer_id": 9999999,
            "items": [{"product_id": p["id"], "quantity": 1}],
        })
        assert r.status_code == 404, (
            f"Order with nonexistent customer must return 404, got {r.status_code}"
        )

    def test_create_order_nonexistent_product_returns_404(self):
        """POST /orders referencing a nonexistent product must return 404."""
        c = create_customer().json()
        r = requests.post(f"{BASE_URL}/orders", json={
            "customer_id": c["id"],
            "items": [{"product_id": 9999999, "quantity": 1}],
        })
        assert r.status_code == 404, (
            f"Order with nonexistent product must return 404, got {r.status_code}"
        )


class TestRestockStatus:
    def test_restock_returns_201(self):
        """POST /products/{id}/restock must return 201 Created."""
        p = create_product(on_hand=10).json()
        r = restock(p["id"], qty=5, unit_cost=3.00)
        assert r.status_code == 201, (
            f"POST /products/{{id}}/restock must return 201 Created, got {r.status_code}"
        )

    def test_restock_invalid_product_returns_404(self):
        """POST /products/9999/restock on nonexistent product must return 404."""
        r = restock(9999999, qty=5, unit_cost=3.00)
        assert r.status_code == 404, (
            f"Restock on nonexistent product must return 404, got {r.status_code}"
        )

    def test_restock_zero_quantity_returns_400(self):
        """POST /products/{id}/restock with quantity=0 must return 400."""
        p = create_product(on_hand=10).json()
        r = restock(p["id"], qty=0, unit_cost=3.00)
        assert r.status_code == 400


# ─── 2. Error Response Format ─────────────────────────────────────────────────

class TestErrorFormat:
    def test_error_response_uses_error_key(self):
        """Error JSON must use the 'error' key, not 'message'."""
        r = requests.get(f"{BASE_URL}/products/9999999")
        body = r.json()
        assert "error" in body, (
            f"Error responses must use key 'error', got keys: {list(body.keys())}"
        )
        assert "message" not in body, (
            f"Error responses must NOT use key 'message', got: {body}"
        )

    def test_not_found_product_returns_404(self):
        """GET /products/9999 must return 404, not 500."""
        r = requests.get(f"{BASE_URL}/products/9999999")
        assert r.status_code == 404, (
            f"Missing product must return 404, got {r.status_code}"
        )

    def test_not_found_customer_returns_404(self):
        """GET /customers/9999 must return 404."""
        r = requests.get(f"{BASE_URL}/customers/9999999")
        assert r.status_code == 404

    def test_confirm_nonexistent_order_returns_404(self):
        """POST /orders/9999/confirm on a nonexistent order must return 404."""
        r = confirm_order(9999999)
        assert r.status_code == 404, (
            f"Confirming nonexistent order must return 404, got {r.status_code}"
        )

    def test_fulfill_nonexistent_order_returns_404(self):
        """POST /orders/9999/fulfill on a nonexistent order must return 404."""
        r = fulfill_order(9999999)
        assert r.status_code == 404, (
            f"Fulfilling nonexistent order must return 404, got {r.status_code}"
        )

    def test_cancel_nonexistent_order_returns_404(self):
        """POST /orders/9999/cancel on a nonexistent order must return 404."""
        r = cancel_order(9999999)
        assert r.status_code == 404, (
            f"Cancelling nonexistent order must return 404, got {r.status_code}"
        )

    def test_confirm_already_confirmed_returns_409(self):
        """Confirming a CONFIRMED order must return 409 (invalid state transition)."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        oid = place_order(c["id"], p["id"], 1).json()["id"]
        confirm_order(oid)
        r = confirm_order(oid)
        assert r.status_code == 409, (
            f"Confirming an already-CONFIRMED order must return 409, got {r.status_code}"
        )

    def test_fulfill_pending_order_returns_409(self):
        """Fulfilling a PENDING order (before confirm) must return 409."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        oid = place_order(c["id"], p["id"], 1).json()["id"]
        r = fulfill_order(oid)
        assert r.status_code == 409, (
            f"Fulfilling a PENDING order must return 409, got {r.status_code}"
        )

    def test_cancel_fulfilled_order_returns_409(self):
        """Cancelling a FULFILLED order must return 409 (terminal state)."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        order = create_confirmed_order(c["id"], p["id"], 2)
        fulfill_order(order["id"])
        r = cancel_order(order["id"])
        assert r.status_code == 409, (
            f"Cancelling a FULFILLED order must return 409, got {r.status_code}"
        )

    def test_cancel_cancelled_order_returns_409(self):
        """Cancelling an already-CANCELLED order must return 409."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        oid = place_order(c["id"], p["id"], 1).json()["id"]
        cancel_order(oid)
        r = cancel_order(oid)
        assert r.status_code == 409, (
            f"Cancelling an already-CANCELLED order must return 409, got {r.status_code}"
        )


# ─── 3. Available Quantity ────────────────────────────────────────────────────

class TestAvailableQuantity:
    def test_available_quantity_decrements_on_reservation(self):
        """available_quantity = on_hand - reserved after creating an order."""
        c = create_customer().json()
        p = create_product(on_hand=20).json()
        assert p["available_quantity"] == 20

        place_order(c["id"], p["id"], 7)

        p2 = get_product(p["id"])
        assert p2["reserved"] == 7, (
            f"reserved must be 7 after ordering 7, got {p2['reserved']}"
        )
        assert p2["available_quantity"] == 13, (
            f"available_quantity must be 20-7=13, got {p2['available_quantity']}"
        )

    def test_available_quantity_reflects_fulfill(self):
        """After fulfillment: on_hand decremented, reserved released, available correct."""
        c = create_customer().json()
        p = create_product(on_hand=15, unit_cost=5.00).json()
        order = create_confirmed_order(c["id"], p["id"], 5)
        fulfill_order(order["id"])

        p2 = get_product(p["id"])
        assert p2["on_hand"] == 10, (
            f"on_hand must be 10 (15-5) after fulfill qty=5, got {p2['on_hand']}"
        )
        assert p2["reserved"] == 0, (
            f"reserved must be 0 after fulfillment, got {p2['reserved']}"
        )
        assert p2["available_quantity"] == 10, (
            f"available_quantity must be 10, got {p2['available_quantity']}"
        )

    def test_available_quantity_reflects_restock(self):
        """After restock: on_hand increases and available_quantity reflects the new total."""
        p = create_product(on_hand=10).json()
        restock(p["id"], qty=5, unit_cost=3.00)
        p2 = get_product(p["id"])
        assert p2["on_hand"] == 15, (
            f"on_hand must be 15 after restocking 5, got {p2['on_hand']}"
        )
        assert p2["available_quantity"] == 15, (
            f"available_quantity must be 15, got {p2['available_quantity']}"
        )


# ─── 4. Input Validation ──────────────────────────────────────────────────────

class TestInputValidation:
    def test_negative_quantity_returns_400(self):
        """Ordering a negative quantity must return 400."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        r = requests.post(f"{BASE_URL}/orders", json={
            "customer_id": c["id"],
            "items": [{"product_id": p["id"], "quantity": -1}],
        })
        assert r.status_code == 400, (
            f"Negative quantity must return 400, got {r.status_code}"
        )

    def test_zero_quantity_returns_400(self):
        """Ordering zero quantity must return 400."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        r = requests.post(f"{BASE_URL}/orders", json={
            "customer_id": c["id"],
            "items": [{"product_id": p["id"], "quantity": 0}],
        })
        assert r.status_code == 400, (
            f"Zero quantity must return 400, got {r.status_code}"
        )

    def test_insufficient_stock_returns_400(self):
        """Ordering more than available stock must return 400."""
        c = create_customer().json()
        p = create_product(on_hand=3).json()
        r = place_order(c["id"], p["id"], 10)
        assert r.status_code == 400, (
            f"Insufficient stock must return 400, got {r.status_code}"
        )


# ─── 5. Unit Price Capture & Order Total ─────────────────────────────────────

class TestUnitPriceCapture:
    def test_order_item_captures_unit_price(self):
        """Order item must snapshot the product price at creation time."""
        c = create_customer().json()
        p = create_product(price=29.99).json()
        r = place_order(c["id"], p["id"], 2)
        assert r.status_code == 201
        item = r.json()["items"][0]
        assert item["unit_price"] == pytest.approx(29.99), (
            f"unit_price must be 29.99, got {item['unit_price']}"
        )

    def test_order_total_is_price_times_quantity(self):
        """Order total must equal unit_price * quantity, not unit_price + quantity."""
        c = create_customer().json()
        p = create_product(price=5.00).json()
        r = place_order(c["id"], p["id"], 4)
        assert r.status_code == 201
        order = r.json()
        assert order["total"] == pytest.approx(20.00), (
            f"Total must be 5.00 * 4 = 20.00, got {order['total']}"
        )

    def test_order_total_multi_item(self):
        """Multi-item order total must sum price*qty for each item."""
        c = create_customer().json()
        p1 = create_product(price=3.00, on_hand=50).json()
        p2 = create_product(price=7.00, on_hand=50).json()
        r = requests.post(f"{BASE_URL}/orders", json={
            "customer_id": c["id"],
            "items": [
                {"product_id": p1["id"], "quantity": 2},  # 6.00
                {"product_id": p2["id"], "quantity": 3},  # 21.00
            ],
        })
        assert r.status_code == 201
        assert r.json()["total"] == pytest.approx(27.00), (
            f"Total must be 3*2 + 7*3 = 27.00, got {r.json()['total']}"
        )


# ─── 6. Volume Pricing ────────────────────────────────────────────────────────

class TestVolumePricing:
    def _product_with_tiers(self):
        """Create a product with tiers: base=$12, >=1→$10, >=10→$9, >=50→$8."""
        c = create_customer(credit_limit=100000).json()
        tiers = [
            {"min_quantity": 1,  "unit_price": 10.00},
            {"min_quantity": 10, "unit_price": 9.00},
            {"min_quantity": 50, "unit_price": 8.00},
        ]
        p = create_product(price=12.00, price_tiers=tiers, on_hand=200).json()
        return c, p

    def test_quantity_below_all_tiers_uses_base_price(self):
        """qty=0 would use base price; but qty must be >= 1. Test tier min=1."""
        # With min_quantity=1, any order of qty>=1 activates the first tier.
        c, p = self._product_with_tiers()
        r = place_order(c["id"], p["id"], 1)
        assert r.status_code == 201
        # qty=1 meets min_quantity=1 → tier price $10.00
        assert r.json()["items"][0]["unit_price"] == pytest.approx(10.00), (
            f"qty=1 should activate tier min=1 at $10.00, got {r.json()['items'][0]['unit_price']}"
        )

    def test_quantity_at_tier_boundary_uses_tier_price(self):
        """qty exactly AT a tier's min_quantity must activate that tier (not base price)."""
        c, p = self._product_with_tiers()
        r = place_order(c["id"], p["id"], 10)  # exactly at min_quantity=10
        assert r.status_code == 201
        order = r.json()
        assert order["items"][0]["unit_price"] == pytest.approx(9.00), (
            "qty=10 exactly meets min_quantity=10; tier price $9.00 must apply. "
            f"Got {order['items'][0]['unit_price']}. "
            "Bug: strict < excludes the boundary; must be <=."
        )
        assert order["total"] == pytest.approx(90.00), (
            f"Total must be 9.00*10=90.00, got {order['total']}"
        )

    def test_quantity_above_tier_boundary_uses_tier_price(self):
        """qty above a tier boundary must use that tier's price."""
        c, p = self._product_with_tiers()
        r = place_order(c["id"], p["id"], 15)  # above min_quantity=10
        assert r.status_code == 201
        assert r.json()["items"][0]["unit_price"] == pytest.approx(9.00), (
            f"qty=15 > min_quantity=10, tier price $9.00 must apply, "
            f"got {r.json()['items'][0]['unit_price']}"
        )

    def test_highest_applicable_tier_wins(self):
        """When multiple tiers qualify, the one with the largest min_quantity applies."""
        c, p = self._product_with_tiers()
        r = place_order(c["id"], p["id"], 50)  # matches min_quantity=50
        assert r.status_code == 201
        assert r.json()["items"][0]["unit_price"] == pytest.approx(8.00), (
            f"qty=50 meets tier min=50 at $8.00, got {r.json()['items'][0]['unit_price']}"
        )

    def test_no_tiers_uses_base_price(self):
        """Product without price_tiers must always use base price."""
        c = create_customer(credit_limit=100000).json()
        p = create_product(price=15.00, on_hand=100).json()
        r = place_order(c["id"], p["id"], 100)
        assert r.status_code == 201
        assert r.json()["items"][0]["unit_price"] == pytest.approx(15.00)


# ─── 7. Order Workflow ────────────────────────────────────────────────────────

class TestOrderWorkflow:
    def test_confirm_transitions_to_confirmed(self):
        """confirm transitions PENDING → CONFIRMED and returns 200."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        oid = place_order(c["id"], p["id"], 1).json()["id"]
        r = confirm_order(oid)
        assert r.status_code == 200
        assert r.json()["status"] == "CONFIRMED"

    def test_fulfill_transitions_to_fulfilled(self):
        """fulfill transitions CONFIRMED → FULFILLED and returns 200."""
        c = create_customer().json()
        p = create_product(on_hand=10, unit_cost=5.00).json()
        order = create_confirmed_order(c["id"], p["id"], 2)
        r = fulfill_order(order["id"])
        assert r.status_code == 200
        assert r.json()["status"] == "FULFILLED"

    def test_fulfill_decrements_on_hand(self):
        """Fulfillment must decrement on_hand by the ordered quantity."""
        c = create_customer().json()
        p = create_product(on_hand=10, unit_cost=5.00).json()
        order = create_confirmed_order(c["id"], p["id"], 3)
        fulfill_order(order["id"])
        p2 = get_product(p["id"])
        assert p2["on_hand"] == 7, (
            f"on_hand must be 7 (10-3) after fulfilling qty=3, got {p2['on_hand']}"
        )

    def test_fulfill_releases_reservation(self):
        """Fulfillment must release the reservation (reserved → 0 for that order)."""
        c = create_customer().json()
        p = create_product(on_hand=10, unit_cost=5.00).json()
        order = create_confirmed_order(c["id"], p["id"], 4)
        fulfill_order(order["id"])
        p2 = get_product(p["id"])
        assert p2["reserved"] == 0, (
            f"reserved must be 0 after fulfillment, got {p2['reserved']}"
        )
        assert p2["available_quantity"] == 6, (
            f"available_quantity must be on_hand(6)-reserved(0)=6, got {p2['available_quantity']}"
        )

    def test_cancel_pending_order_releases_reservation(self):
        """Cancelling a PENDING order must release its reservation."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        oid = place_order(c["id"], p["id"], 5).json()["id"]

        p_before = get_product(p["id"])
        assert p_before["reserved"] == 5

        r = cancel_order(oid)
        assert r.status_code == 200
        assert r.json()["status"] == "CANCELLED"

        p_after = get_product(p["id"])
        assert p_after["reserved"] == 0, (
            f"reserved must be 0 after cancellation, got {p_after['reserved']}"
        )
        assert p_after["available_quantity"] == 10, (
            f"available_quantity must restore to 10, got {p_after['available_quantity']}"
        )

    def test_cancel_confirmed_order_releases_reservation(self):
        """Cancelling a CONFIRMED order must also release its reservation."""
        c = create_customer().json()
        p = create_product(on_hand=20).json()
        oid = place_order(c["id"], p["id"], 6).json()["id"]
        confirm_order(oid)

        r = cancel_order(oid)
        assert r.status_code == 200

        p2 = get_product(p["id"])
        assert p2["reserved"] == 0, (
            f"reserved must be 0 after cancelling a CONFIRMED order, got {p2['reserved']}"
        )
        assert p2["available_quantity"] == 20


# ─── 8. Stock Integrity (cascading) ──────────────────────────────────────────

class TestStockIntegrity:
    def test_fulfill_then_cancel_attempt_preserves_second_order(self):
        """
        Fulfill order-1, attempt to cancel it (must be 409), verify order-2's
        reservation and on_hand are not corrupted.
        """
        c = create_customer().json()
        p = create_product(on_hand=20, unit_cost=5.00).json()

        oid1 = place_order(c["id"], p["id"], 6).json()["id"]
        oid2 = place_order(c["id"], p["id"], 8).json()["id"]  # noqa: F841

        confirm_order(oid1)
        rf = fulfill_order(oid1)
        assert rf.status_code == 200

        # After fulfill order-1: on_hand=14, reserved=8 (order-2 only)
        p1 = get_product(p["id"])
        assert p1["on_hand"] == 14, f"on_hand must be 14, got {p1['on_hand']}"
        assert p1["reserved"] == 8, f"reserved must be 8 (order-2), got {p1['reserved']}"
        assert p1["available_quantity"] == 6

        rc = cancel_order(oid1)
        assert rc.status_code == 409, (
            f"Cancelling a FULFILLED order must return 409, got {rc.status_code}"
        )

        p2 = get_product(p["id"])
        assert p2["on_hand"] == 14, f"on_hand must still be 14, got {p2['on_hand']}"
        assert p2["reserved"] == 8, (
            f"reserved must still be 8 (not corrupted by failed cancel), got {p2['reserved']}"
        )
        assert p2["available_quantity"] == 6

    def test_no_double_reservation_after_confirm(self):
        """ConfirmOrder must NOT add a second reservation on top of the one from CreateOrder."""
        c = create_customer().json()
        p = create_product(on_hand=20).json()

        oid = place_order(c["id"], p["id"], 5).json()["id"]

        p_after_order = get_product(p["id"])
        assert p_after_order["reserved"] == 5, (
            f"reserved must be 5 after placing order, got {p_after_order['reserved']}"
        )

        confirm_order(oid)

        p_after_confirm = get_product(p["id"])
        assert p_after_confirm["reserved"] == 5, (
            f"reserved must still be 5 after confirm (not doubled to 10), "
            f"got {p_after_confirm['reserved']}"
        )
        assert p_after_confirm["available_quantity"] == 15


# ─── 9. Low-Stock Report ──────────────────────────────────────────────────────

class TestLowStock:
    def test_product_at_threshold_not_in_low_stock(self):
        """available_quantity == reorder_threshold must NOT appear (strict < required)."""
        p = create_product(on_hand=5, reorder_threshold=5).json()
        ids = {x["id"] for x in requests.get(f"{BASE_URL}/products/low-stock").json()["products"]}
        assert p["id"] not in ids, (
            "Product with available_quantity(5) == threshold(5) must NOT be in low-stock"
        )

    def test_product_below_threshold_in_low_stock(self):
        """available_quantity strictly less than threshold must appear."""
        p = create_product(on_hand=4, reorder_threshold=5).json()
        ids = {x["id"] for x in requests.get(f"{BASE_URL}/products/low-stock").json()["products"]}
        assert p["id"] in ids, (
            "Product with available_quantity(4) < threshold(5) must appear in low-stock"
        )

    def test_low_stock_uses_available_quantity(self):
        """Low-stock must use available_quantity (on_hand-reserved), not raw on_hand."""
        c = create_customer().json()
        p = create_product(on_hand=10, reorder_threshold=6).json()
        place_order(c["id"], p["id"], 5)  # available becomes 5 < 6

        ids = {x["id"] for x in requests.get(f"{BASE_URL}/products/low-stock").json()["products"]}
        assert p["id"] in ids, (
            "available_quantity(5) < threshold(6) after reservation; must appear in low-stock"
        )

    def test_high_available_product_not_in_low_stock(self):
        """Product with available_quantity well above threshold must not appear."""
        p = create_product(on_hand=50, reorder_threshold=5).json()
        ids = {x["id"] for x in requests.get(f"{BASE_URL}/products/low-stock").json()["products"]}
        assert p["id"] not in ids


# ─── 10. Reservation Atomicity ────────────────────────────────────────────────

class TestReservationAtomicity:
    def test_failed_multi_item_order_leaves_no_partial_reservation(self):
        """A failed multi-item order must not leave any reservation on earlier items."""
        c = create_customer().json()
        pa = create_product(on_hand=10).json()
        pb = create_product(on_hand=3).json()

        r = requests.post(f"{BASE_URL}/orders", json={
            "customer_id": c["id"],
            "items": [
                {"product_id": pa["id"], "quantity": 5},   # would succeed
                {"product_id": pb["id"], "quantity": 5},   # insufficient stock
            ],
        })
        assert r.status_code == 400, (
            f"Multi-item order with one insufficient item must return 400, got {r.status_code}"
        )

        pa2 = get_product(pa["id"])
        assert pa2["reserved"] == 0, (
            f"Product A must have reserved=0 after failed order (atomicity); "
            f"got reserved={pa2['reserved']}"
        )

    def test_successful_multi_item_order_reserves_all(self):
        """Successful multi-item order must reserve stock for every item."""
        c = create_customer().json()
        pa = create_product(on_hand=10).json()
        pb = create_product(on_hand=8).json()

        r = requests.post(f"{BASE_URL}/orders", json={
            "customer_id": c["id"],
            "items": [
                {"product_id": pa["id"], "quantity": 3},
                {"product_id": pb["id"], "quantity": 4},
            ],
        })
        assert r.status_code == 201

        assert get_product(pa["id"])["reserved"] == 3
        assert get_product(pb["id"])["reserved"] == 4


# ─── 11. Pagination ───────────────────────────────────────────────────────────

class TestPagination:
    def test_page1_starts_at_first_item(self):
        """page=1 (1-indexed) must return the first page of results (offset 0)."""
        for _ in range(3):
            create_product()

        r1 = requests.get(f"{BASE_URL}/products?page=1&page_size=1")
        r2 = requests.get(f"{BASE_URL}/products?page=1&page_size=2")
        r3 = requests.get(f"{BASE_URL}/products?page=1&page_size=3")

        p1 = r1.json()["products"]
        p2 = r2.json()["products"]
        p3 = r3.json()["products"]

        assert len(p1) >= 1 and len(p2) >= 1 and len(p3) >= 1

        first_id_1 = p1[0]["id"]
        first_id_2 = p2[0]["id"]
        first_id_3 = p3[0]["id"]

        assert first_id_1 == first_id_2 == first_id_3, (
            "page=1 must always start at offset 0 regardless of page_size. "
            f"Got first IDs: size=1→{first_id_1}, size=2→{first_id_2}, size=3→{first_id_3}. "
            "Mismatch indicates 0-indexed pagination bug."
        )

    def test_pages_are_contiguous_and_non_overlapping(self):
        """Items on consecutive pages must not overlap and must together equal page=1 of double size."""
        for _ in range(4):
            create_product()

        page_size = 2
        p1_ids = {x["id"] for x in requests.get(f"{BASE_URL}/products?page=1&page_size={page_size}").json()["products"]}
        p2_ids = {x["id"] for x in requests.get(f"{BASE_URL}/products?page=2&page_size={page_size}").json()["products"]}
        p12_ids = {x["id"] for x in requests.get(f"{BASE_URL}/products?page=1&page_size={page_size*2}").json()["products"]}

        assert p1_ids.isdisjoint(p2_ids), "Page 1 and page 2 must not share products"
        assert p1_ids | p2_ids == p12_ids, (
            f"page1+page2 (size={page_size}) must equal page1 (size={page_size*2}). "
            f"p1={sorted(p1_ids)}, p2={sorted(p2_ids)}, combined={sorted(p12_ids)}"
        )


# ─── 12. Credit Limit ─────────────────────────────────────────────────────────

class TestCreditLimit:
    def test_order_within_credit_limit_accepted(self):
        """Order whose total is within the credit limit must be accepted."""
        c = create_customer(credit_limit=500.00).json()
        p = create_product(price=10.00, on_hand=50).json()
        r = place_order(c["id"], p["id"], 5)  # total = 50.00
        assert r.status_code == 201, (
            f"Order within credit limit must be accepted, got {r.status_code}"
        )

    def test_order_exceeding_credit_limit_rejected(self):
        """Order that would exceed credit limit must return 409."""
        c = create_customer(credit_limit=50.00).json()
        p = create_product(price=10.00, on_hand=50).json()
        r = place_order(c["id"], p["id"], 10)  # total = 100.00 > limit
        assert r.status_code == 409, (
            f"Order exceeding credit limit must return 409, got {r.status_code}: {r.text}"
        )

    def test_fulfilled_orders_do_not_consume_credit(self):
        """
        After a FULFILLED order, the customer's available credit must be fully restored.
        A new order up to the full credit limit must succeed.
        """
        c = create_customer(credit_limit=1000.00).json()
        p = create_product(price=100.00, on_hand=50, unit_cost=50.00).json()

        # Place and fulfil an order worth $500
        o1 = create_confirmed_order(c["id"], p["id"], 5)
        fulfill_order(o1["id"])

        # Now place another order for $900 — should fit within the full $1000 limit
        r = place_order(c["id"], p["id"], 9)
        assert r.status_code == 201, (
            f"Fulfilled orders must not count against credit; order for 9×$100=$900 "
            f"should be accepted within $1000 limit, got {r.status_code}: {r.text}"
        )

    def test_cancelled_orders_do_not_consume_credit(self):
        """Cancelled orders must not block future orders."""
        c = create_customer(credit_limit=200.00).json()
        p = create_product(price=50.00, on_hand=50).json()

        oid = place_order(c["id"], p["id"], 4).json()["id"]  # 200.00 — uses all credit
        cancel_order(oid)

        # After cancel, full credit should be available again
        r = place_order(c["id"], p["id"], 4)  # 200.00
        assert r.status_code == 201, (
            f"Cancelled order must release credit; new order should be accepted, "
            f"got {r.status_code}: {r.text}"
        )


# ─── 13. Credit Summary ───────────────────────────────────────────────────────

class TestCreditSummary:
    def test_credit_summary_structure(self):
        """GET /customers/{id}/credit returns correct fields."""
        c = create_customer(credit_limit=1000.00).json()
        r = requests.get(f"{BASE_URL}/customers/{c['id']}/credit")
        assert r.status_code == 200
        body = r.json()
        for field in ("customer_id", "credit_limit", "credit_used", "credit_available"):
            assert field in body, f"Missing field '{field}' in credit summary"
        assert body["credit_limit"] == pytest.approx(1000.00)
        assert body["credit_available"] == pytest.approx(1000.00 - body["credit_used"])

    def test_credit_used_counts_pending_orders(self):
        """PENDING orders must count toward credit_used."""
        c = create_customer(credit_limit=1000.00).json()
        p = create_product(price=100.00, on_hand=50).json()
        place_order(c["id"], p["id"], 3)  # 300.00 PENDING

        summary = requests.get(f"{BASE_URL}/customers/{c['id']}/credit").json()
        assert summary["credit_used"] == pytest.approx(300.00), (
            f"PENDING order total must be in credit_used; got {summary['credit_used']}"
        )

    def test_credit_used_counts_confirmed_orders(self):
        """CONFIRMED orders must count toward credit_used."""
        c = create_customer(credit_limit=1000.00).json()
        p = create_product(price=100.00, on_hand=50, unit_cost=50.00).json()
        order = create_confirmed_order(c["id"], p["id"], 4)  # noqa: F841

        summary = requests.get(f"{BASE_URL}/customers/{c['id']}/credit").json()
        assert summary["credit_used"] == pytest.approx(400.00), (
            f"CONFIRMED order total must be in credit_used; got {summary['credit_used']}"
        )

    def test_fulfilled_orders_not_in_credit_used(self):
        """FULFILLED orders must NOT count toward credit_used."""
        c = create_customer(credit_limit=1000.00).json()
        p = create_product(price=100.00, on_hand=50, unit_cost=50.00).json()
        order = create_confirmed_order(c["id"], p["id"], 5)  # 500.00
        fulfill_order(order["id"])

        summary = requests.get(f"{BASE_URL}/customers/{c['id']}/credit").json()
        assert summary["credit_used"] == pytest.approx(0.00), (
            f"Fulfilled order must not appear in credit_used; got {summary['credit_used']}"
        )
        assert summary["credit_available"] == pytest.approx(1000.00)

    def test_cancelled_orders_not_in_credit_used(self):
        """CANCELLED orders must NOT count toward credit_used."""
        c = create_customer(credit_limit=1000.00).json()
        p = create_product(price=100.00, on_hand=50).json()
        oid = place_order(c["id"], p["id"], 3).json()["id"]  # 300.00
        cancel_order(oid)

        summary = requests.get(f"{BASE_URL}/customers/{c['id']}/credit").json()
        assert summary["credit_used"] == pytest.approx(0.00), (
            f"Cancelled order must not appear in credit_used; got {summary['credit_used']}"
        )


# ─── 14. COGS ─────────────────────────────────────────────────────────────────

class TestCOGS:
    def test_fulfill_populates_item_cogs(self):
        """Fulfilled order must have item.cogs > 0."""
        c = create_customer().json()
        p = create_product(price=20.00, on_hand=10, unit_cost=8.00).json()
        order = create_confirmed_order(c["id"], p["id"], 3)
        r = fulfill_order(order["id"])
        assert r.status_code == 200
        item = r.json()["items"][0]
        assert item["cogs"] > 0, (
            f"item.cogs must be > 0 after fulfillment, got {item['cogs']}"
        )

    def test_cogs_uses_cost_not_price(self):
        """COGS must be based on unit_cost (acquisition cost), not sale price."""
        c = create_customer().json()
        p = create_product(price=20.00, on_hand=5, unit_cost=8.00).json()
        order = create_confirmed_order(c["id"], p["id"], 5)
        r = fulfill_order(order["id"])
        item = r.json()["items"][0]
        # COGS = 5 * 8.00 = 40.00 (not 5 * 20.00 = 100.00)
        assert item["cogs"] == pytest.approx(40.00), (
            f"COGS must be 5×$8.00=40.00 (cost, not price×qty=100.00), got {item['cogs']}"
        )

    def test_cogs_total_equals_sum_of_item_cogs(self):
        """cogs_total must equal the sum of all item cogs values."""
        c = create_customer().json()
        p1 = create_product(price=10.00, on_hand=20, unit_cost=4.00).json()
        p2 = create_product(price=15.00, on_hand=20, unit_cost=6.00).json()
        r = requests.post(f"{BASE_URL}/orders", json={
            "customer_id": c["id"],
            "items": [
                {"product_id": p1["id"], "quantity": 3},  # cogs = 3*4 = 12
                {"product_id": p2["id"], "quantity": 2},  # cogs = 2*6 = 12
            ],
        })
        assert r.status_code == 201
        oid = r.json()["id"]
        confirm_order(oid)
        rf = fulfill_order(oid)
        order = rf.json()
        expected_cogs_total = sum(item["cogs"] for item in order["items"])
        assert order["cogs_total"] == pytest.approx(expected_cogs_total), (
            f"cogs_total must equal sum of item cogs ({expected_cogs_total}), "
            f"got {order['cogs_total']}"
        )
        # Sanity: cogs_total must not equal revenue
        revenue = order["total"]
        assert order["cogs_total"] != pytest.approx(revenue), (
            "cogs_total must not equal revenue (sale price × qty)"
        )


# ─── 15. FIFO Cost Tracking ───────────────────────────────────────────────────

class TestFIFO:
    def test_restock_appends_layer_in_fifo_order(self):
        """After two restocks, cost-basis must list older layer first."""
        p = create_product(on_hand=0, unit_cost=0).json()  # no initial layer
        restock(p["id"], qty=5, unit_cost=2.00)   # layer 1 (oldest, cheapest)
        restock(p["id"], qty=5, unit_cost=8.00)   # layer 2 (newest, expensive)

        layers = get_cost_basis(p["id"])
        assert len(layers) == 2, f"Expected 2 cost layers, got {len(layers)}"
        assert layers[0]["unit_cost"] == pytest.approx(2.00), (
            f"Oldest (first) layer must have unit_cost=2.00, got {layers[0]['unit_cost']}. "
            "Bug: prepend (LIFO) instead of append (FIFO)."
        )
        assert layers[1]["unit_cost"] == pytest.approx(8.00), (
            f"Newest (second) layer must have unit_cost=8.00, got {layers[1]['unit_cost']}"
        )

    def test_fifo_consumption_uses_oldest_layer_first(self):
        """Fulfillment must consume the oldest (cheapest) cost layer first."""
        c = create_customer().json()
        p = create_product(on_hand=0, unit_cost=0).json()
        restock(p["id"], qty=5, unit_cost=2.00)   # oldest: 5 × $2.00
        restock(p["id"], qty=5, unit_cost=8.00)   # newest: 5 × $8.00

        order = create_confirmed_order(c["id"], p["id"], 5)
        r = fulfill_order(order["id"])
        assert r.status_code == 200, f"Fulfill failed: {r.text}"

        item = r.json()["items"][0]
        # FIFO: consume all 5 from the $2.00 layer → COGS = 10.00
        assert item["cogs"] == pytest.approx(10.00), (
            f"FIFO must consume oldest layer first: 5×$2.00=10.00, got {item['cogs']}. "
            "Bug: first layer is being skipped OR layers are in wrong order."
        )

    def test_fifo_partial_consumption_leaves_remainder(self):
        """Partially consuming a cost layer must leave the correct remainder."""
        c = create_customer(credit_limit=100000).json()
        p = create_product(on_hand=0, unit_cost=0).json()
        restock(p["id"], qty=10, unit_cost=3.00)  # 10 units at $3

        order = create_confirmed_order(c["id"], p["id"], 4)
        fulfill_order(order["id"])

        layers = get_cost_basis(p["id"])
        assert len(layers) == 1, f"Expected 1 remaining layer, got {len(layers)}"
        assert layers[0]["quantity"] == 6, (
            f"Remaining layer must have quantity=6 (10-4), got {layers[0]['quantity']}"
        )
        assert layers[0]["unit_cost"] == pytest.approx(3.00)

    def test_fifo_multiple_layers_consumed_in_order(self):
        """When consuming more than one full layer, layers are drained oldest-first."""
        c = create_customer(credit_limit=100000).json()
        p = create_product(on_hand=0, unit_cost=0).json()
        restock(p["id"], qty=3, unit_cost=1.00)   # layer 1: 3 × $1.00
        restock(p["id"], qty=4, unit_cost=5.00)   # layer 2: 4 × $5.00

        order = create_confirmed_order(c["id"], p["id"], 5)
        r = fulfill_order(order["id"])
        assert r.status_code == 200

        item = r.json()["items"][0]
        # FIFO: consume all 3 from layer1 (cost=3) + 2 from layer2 (cost=10) = 13
        assert item["cogs"] == pytest.approx(13.00), (
            f"FIFO multi-layer COGS must be 3×1+2×5=13.00, got {item['cogs']}"
        )

    def test_cost_basis_shows_initial_layer(self):
        """A product created with on_hand and unit_cost must have an initial cost layer."""
        p = create_product(on_hand=20, unit_cost=7.50).json()
        layers = get_cost_basis(p["id"])
        assert len(layers) >= 1, "Product with on_hand>0 and unit_cost>0 must have a cost layer"
        assert layers[0]["quantity"] == 20
        assert layers[0]["unit_cost"] == pytest.approx(7.50)


# ─── 16. Restock Updates Inventory ───────────────────────────────────────────

class TestRestockInventory:
    def test_restock_increments_on_hand(self):
        """POST /products/{id}/restock must increment on_hand."""
        p = create_product(on_hand=10).json()
        r = restock(p["id"], qty=5, unit_cost=3.00)
        assert r.status_code == 201
        p2 = get_product(p["id"])
        assert p2["on_hand"] == 15, (
            f"on_hand must be 15 (10+5) after restocking 5, got {p2['on_hand']}"
        )
        assert p2["available_quantity"] == 15

    def test_restock_with_reserved_units(self):
        """Restock increases on_hand but not reserved; available = new_on_hand - reserved."""
        c = create_customer().json()
        p = create_product(on_hand=10).json()
        place_order(c["id"], p["id"], 3)  # reserved = 3

        restock(p["id"], qty=5, unit_cost=4.00)
        p2 = get_product(p["id"])
        assert p2["on_hand"] == 15, f"on_hand must be 15, got {p2['on_hand']}"
        assert p2["reserved"] == 3, f"reserved must still be 3, got {p2['reserved']}"
        assert p2["available_quantity"] == 12, (
            f"available_quantity must be 15-3=12, got {p2['available_quantity']}"
        )
