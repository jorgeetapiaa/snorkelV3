"""Milestone 4: Senior discount pricing and pagination correctness."""
import subprocess

import requests

BASE = "http://127.0.0.1:3000/api"


class TestMilestone4:
    def test_senior_discount(self):
        """Customer aged exactly 65 receives a senior discount of exactly 10%, applied after group/member discounts."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C_SENIOR", "eventId": "E1", "seatIds": ["F115", "F116", "F117", "F118"],
            "hasCancellationCoverage": True,
        })
        assert res.status_code == 201, f"Booking failed: {res.text}"
        data = res.json()["data"]
        assert data["totalPrice"] > 0
        breakdown = data["priceBreakdown"]
        assert breakdown["loyaltyDiscount"] > 0, "Senior discount should be applied for age 65"
        assert "senior" in breakdown.get("discountsApplied", []), "discountsApplied should include 'senior'"

        subtotal = breakdown["subtotal"]
        group_discount = breakdown["groupDiscount"]
        loyalty_discount = breakdown["loyaltyDiscount"]
        assert "member" not in breakdown.get("discountsApplied", []), "C_SENIOR is not a member; no member discount expected"
        expected_senior = round((subtotal - group_discount) * 0.10, 2)
        assert abs(loyalty_discount - expected_senior) < 0.01, (
            f"Senior discount must be exactly 10% of the amount remaining after the group discount: "
            f"expected {expected_senior}, got {loyalty_discount}"
        )

    def test_no_senior_discount_at_64(self):
        """Customer aged exactly 64 must not receive a senior discount — threshold is 65."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C_SENIOR64", "eventId": "E1", "seatIds": ["F71", "F72", "F73", "F74"],
            "hasCancellationCoverage": True,
        })
        assert res.status_code == 201, f"Booking failed: {res.text}"
        breakdown = res.json()["data"]["priceBreakdown"]
        assert "senior" not in breakdown.get("discountsApplied", []), (
            "Customer aged 64 must not receive a senior discount (threshold is 65)"
        )

    def test_member_and_senior_discount_both_apply(self):
        """Customer who is both a member and aged 65 must receive both member and senior discounts."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C_MEMBER_SENIOR", "eventId": "E1", "seatIds": ["F81", "F82", "F83", "F84"],
            "hasCancellationCoverage": True,
        })
        assert res.status_code == 201, f"Booking failed: {res.text}"
        breakdown = res.json()["data"]["priceBreakdown"]
        applied = breakdown.get("discountsApplied", [])
        assert "member" in applied, "Member discount must be applied for isMember=true customer"
        assert "senior" in applied, "Senior discount must be applied for age 65 customer"
        subtotal = breakdown["subtotal"]
        group_discount = breakdown["groupDiscount"]
        loyalty_discount = breakdown["loyaltyDiscount"]
        expected_member = round(subtotal * 0.10, 2)
        expected_senior = round((subtotal - group_discount - expected_member) * 0.10, 2)
        assert abs(loyalty_discount - (expected_member + expected_senior)) < 0.02, (
            f"Total loyalty discount should be member ({expected_member}) + senior ({expected_senior}), "
            f"got {loyalty_discount}"
        )

    def test_pagination(self):
        """Execute the Paginator TypeScript unit tests."""
        r = subprocess.run(
            ["/app/node_modules/.bin/tsx", "/tests/test_page.ts"],
            capture_output=True, text=True, timeout=30,
        )
        assert r.returncode == 0, f"Paginator tests failed:\n{r.stdout}\n{r.stderr}"
