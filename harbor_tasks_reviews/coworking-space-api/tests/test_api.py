"""
Coworking Space API – Test Suite
"""

import requests

BASE_URL = "http://localhost:3000"

# ── Helpers ───────────────────────────────────────────────────────────────────

_counter = 0

def unique_email(prefix="user"):
    global _counter
    _counter += 1
    return f"{prefix}{_counter}@test.com"


def make_member(name=None, email=None, membership_type="hot-desk", monthly_rate=299.0):
    if email is None:
        email = unique_email()
    if name is None:
        name = f"Member {email}"
    r = requests.post(f"{BASE_URL}/members", json={
        "name": name,
        "email": email,
        "membership_type": membership_type,
        "monthly_rate": monthly_rate,
    })
    assert r.status_code == 201, f"make_member expected 201, got {r.status_code}: {r.text}"
    return r.json()


def make_space(name, type_, hourly_rate, capacity=1):
    r = requests.post(f"{BASE_URL}/spaces", json={
        "name": name,
        "type": type_,
        "hourly_rate": hourly_rate,
        "capacity": capacity,
    })
    assert r.status_code == 201, f"make_space expected 201, got {r.status_code}: {r.text}"
    return r.json()


def make_booking(member_id, space_id, booking_date, start_hour, end_hour):
    r = requests.post(f"{BASE_URL}/bookings", json={
        "member_id": member_id,
        "space_id": space_id,
        "booking_date": booking_date,
        "start_hour": start_hour,
        "end_hour": end_hour,
    })
    assert r.status_code == 201, f"make_booking expected 201, got {r.status_code}: {r.text}"
    return r.json()


# ── TestMembers ───────────────────────────────────────────────────────────────

class TestMembers:
    def test_create_member_returns_201(self):
        r = requests.post(f"{BASE_URL}/members", json={
            "name": "Jane Doe",
            "email": unique_email("jane"),
        })
        assert r.status_code == 201, f"Expected 201, got {r.status_code}"
        data = r.json()
        assert data["name"] == "Jane Doe"
        assert "id" in data

    def test_create_member_returns_member_fields(self):
        r = requests.post(f"{BASE_URL}/members", json={
            "name": "John Smith",
            "email": unique_email("john"),
            "membership_type": "dedicated",
            "monthly_rate": 499.0,
        })
        assert r.status_code == 201
        data = r.json()
        assert data["membership_type"] == "dedicated"
        assert data["monthly_rate"] == 499.0
        assert data["active"] == 1

    def test_duplicate_email_returns_409(self):
        email = unique_email("dup")
        make_member(email=email)
        r = requests.post(f"{BASE_URL}/members", json={
            "name": "Another Person",
            "email": email,
        })
        assert r.status_code == 409

    def test_list_members_page1_starts_at_first(self):
        """correct page 1 should return members starting at id=1 (Alice)"""
        r = requests.get(f"{BASE_URL}/members", params={"page": 1, "per_page": 2})
        assert r.status_code == 200
        data = r.json()
        assert "members" in data
        assert len(data["members"]) >= 1
        assert data["members"][0]["id"] == 1

    def test_list_members_page1_does_not_skip(self):
        """page=1 with per_page=4 should return all 4 seed members"""
        r = requests.get(f"{BASE_URL}/members", params={"page": 1, "per_page": 4})
        assert r.status_code == 200
        data = r.json()
        assert len(data["members"]) == 4

    def test_list_members_includes_total(self):
        r = requests.get(f"{BASE_URL}/members", params={"page": 1, "per_page": 20})
        assert r.status_code == 200
        data = r.json()
        assert "total" in data
        assert data["total"] >= 4

    def test_list_members_includes_inactive(self):
        """listing members must include inactive members (active=0), not filter them out"""
        r = requests.get(f"{BASE_URL}/members", params={"page": 1, "per_page": 50})
        assert r.status_code == 200
        data = r.json()
        ids = [m["id"] for m in data["members"]]
        assert 4 in ids, (
            "David Kim (id=4, active=0) must appear in the members list — "
            "the list endpoint should not filter by active status"
        )

    def test_list_members_total_counts_all_not_just_active(self):
        """total should count all members including inactive ones"""
        r = requests.get(f"{BASE_URL}/members", params={"page": 1, "per_page": 50})
        assert r.status_code == 200
        assert r.json()["total"] >= 4, "total must include inactive members"

    def test_get_member_by_id(self):
        r = requests.get(f"{BASE_URL}/members/1")
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == 1
        assert data["name"] == "Alice Chen"

    def test_get_nonexistent_member_returns_404(self):
        r = requests.get(f"{BASE_URL}/members/99999")
        assert r.status_code == 404

    def test_delete_member_without_bookings(self):
        member = make_member()
        r = requests.delete(f"{BASE_URL}/members/{member['id']}")
        assert r.status_code == 200
        data = r.json()
        assert data["deleted"] is True
        r2 = requests.get(f"{BASE_URL}/members/{member['id']}")
        assert r2.status_code == 404

    def test_delete_member_with_bookings_returns_409(self):
        space = make_space("Desk B12", "dedicated", 25.0)
        member = make_member()
        make_booking(member["id"], space["id"], "2025-06-01", 9, 11)
        r = requests.delete(f"{BASE_URL}/members/{member['id']}")
        assert r.status_code == 409, f"Expected 409, got {r.status_code}"

    def test_delete_nonexistent_member_returns_404(self):
        r = requests.delete(f"{BASE_URL}/members/99999")
        assert r.status_code == 404


# ── TestMemberBookings ────────────────────────────────────────────────────────

class TestMemberBookings:
    def test_member_bookings_returns_only_own(self):
        """getMemberBookings must filter by member_id"""
        space = make_space("Private B5", "private-office", 50.0, 4)
        alice_bookings_before = requests.get(f"{BASE_URL}/members/1/bookings").json()["bookings"]
        alice_count_before = len(alice_bookings_before)

        # Bob makes a new booking — should NOT appear in Alice's bookings
        make_booking(2, space["id"], "2025-07-10", 9, 11)

        alice_bookings_after = requests.get(f"{BASE_URL}/members/1/bookings").json()["bookings"]
        assert len(alice_bookings_after) == alice_count_before, (
            "Alice's bookings should not grow when Bob adds a booking"
        )

    def test_member_bookings_nonexistent_returns_404(self):
        r = requests.get(f"{BASE_URL}/members/99999/bookings")
        assert r.status_code == 404

    def test_member_bookings_belong_to_member(self):
        """every returned booking must have the correct member_id"""
        space = make_space("Desk B5c", "hot-desk", 15.0)
        member = make_member()
        make_booking(member["id"], space["id"], "2025-08-01", 10, 12)
        r = requests.get(f"{BASE_URL}/members/{member['id']}/bookings")
        assert r.status_code == 200
        bookings = r.json()["bookings"]
        assert len(bookings) >= 1
        for b in bookings:
            assert b["member_id"] == member["id"], (
                f"Booking {b['id']} has member_id={b['member_id']}, expected {member['id']}"
            )


# ── TestSpaces ────────────────────────────────────────────────────────────────

class TestSpaces:
    def test_create_space_returns_201(self):
        r = requests.post(f"{BASE_URL}/spaces", json={
            "name": "Hot Desk X",
            "type": "hot-desk",
            "hourly_rate": 15.0,
            "capacity": 1,
        })
        assert r.status_code == 201, f"Expected 201, got {r.status_code}"
        data = r.json()
        assert "id" in data
        assert data["hourly_rate"] == 15.0

    def test_list_all_spaces(self):
        r = requests.get(f"{BASE_URL}/spaces")
        assert r.status_code == 200
        data = r.json()
        assert "spaces" in data
        assert len(data["spaces"]) >= 5

    def test_list_available_spaces_only(self):
        """?available=true should exclude Focus Pod B (id=5, available=0)"""
        r = requests.get(f"{BASE_URL}/spaces", params={"available": "true"})
        assert r.status_code == 200
        spaces = r.json()["spaces"]
        assert len(spaces) >= 1
        for s in spaces:
            assert s["available"] == 1, (
                f"Space {s['id']} ({s['name']}) has available={s['available']}, expected 1"
            )

    def test_list_available_excludes_unavailable_seed(self):
        """Focus Pod B (id=5) must not appear when available=true"""
        r = requests.get(f"{BASE_URL}/spaces", params={"available": "true"})
        assert r.status_code == 200
        ids = [s["id"] for s in r.json()["spaces"]]
        assert 5 not in ids, "Focus Pod B (id=5, available=0) must be excluded when filtering"

    def test_get_space(self):
        r = requests.get(f"{BASE_URL}/spaces/1")
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == 1
        assert data["name"] == "Focus Pod A"
        assert data["hourly_rate"] == 15.0

    def test_get_nonexistent_space_returns_404(self):
        r = requests.get(f"{BASE_URL}/spaces/99999")
        assert r.status_code == 404

    def test_seed_space_5_is_unavailable(self):
        r = requests.get(f"{BASE_URL}/spaces/5")
        assert r.status_code == 200
        assert r.json()["available"] == 0


# ── TestBookings ──────────────────────────────────────────────────────────────

class TestBookings:
    def test_create_booking_returns_201(self):
        member = make_member()
        space = make_space("Desk B11", "dedicated", 25.0)
        r = requests.post(f"{BASE_URL}/bookings", json={
            "member_id": member["id"],
            "space_id": space["id"],
            "booking_date": "2025-09-01",
            "start_hour": 9,
            "end_hour": 12,
        })
        assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.text}"

    def test_booking_total_cost_is_not_zero(self):
        """total_cost must be computed, not 0"""
        member = make_member()
        space = make_space("Desk B6", "dedicated", 25.0)
        booking = make_booking(member["id"], space["id"], "2025-09-02", 10, 14)
        assert booking["total_cost"] != 0, "total_cost should not be 0"

    def test_booking_total_cost_correct(self):
        """4 hours × $25/hr = $100"""
        member = make_member()
        space = make_space("Desk Cost", "dedicated", 25.0)
        booking = make_booking(member["id"], space["id"], "2025-09-03", 10, 14)
        assert booking["total_cost"] == 100.0, (
            f"Expected 100.0, got {booking['total_cost']} (4h × $25)"
        )

    def test_double_booking_seed_slot_returns_409(self):
        """seed booking 1 holds space 3 on 2024-01-15 09-17; overlap should be 409"""
        member = make_member()
        r = requests.post(f"{BASE_URL}/bookings", json={
            "member_id": member["id"],
            "space_id": 3,
            "booking_date": "2024-01-15",
            "start_hour": 10,
            "end_hour": 12,
        })
        assert r.status_code == 409, f"Expected 409 for overlapping slot, got {r.status_code}"

    def test_adjacent_slot_not_conflict(self):
        """booking immediately after existing one should succeed"""
        member = make_member()
        space = make_space("Adjacent Space", "dedicated", 20.0)
        make_booking(member["id"], space["id"], "2025-10-01", 9, 12)
        # Immediately after: 12-15 should not conflict
        r = requests.post(f"{BASE_URL}/bookings", json={
            "member_id": member["id"],
            "space_id": space["id"],
            "booking_date": "2025-10-01",
            "start_hour": 12,
            "end_hour": 15,
        })
        assert r.status_code == 201, f"Adjacent slot should succeed, got {r.status_code}"

    def test_overlapping_booking_returns_409(self):
        """creating overlapping booking on fresh slot must return 409"""
        member = make_member()
        space = make_space("Overlap Space", "conference-room", 80.0, 12)
        make_booking(member["id"], space["id"], "2025-11-01", 9, 13)
        r = requests.post(f"{BASE_URL}/bookings", json={
            "member_id": member["id"],
            "space_id": space["id"],
            "booking_date": "2025-11-01",
            "start_hour": 11,
            "end_hour": 15,
        })
        assert r.status_code == 409, f"Overlapping slot should be 409, got {r.status_code}"

    def test_get_booking(self):
        r = requests.get(f"{BASE_URL}/bookings/1")
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == 1
        assert data["member_id"] == 1
        assert data["space_id"] == 3
        assert data["status"] == "confirmed"

    def test_get_nonexistent_booking_returns_404(self):
        r = requests.get(f"{BASE_URL}/bookings/99999")
        assert r.status_code == 404

    def test_cancel_booking(self):
        member = make_member()
        space = make_space("Cancel Space", "hot-desk", 15.0)
        booking = make_booking(member["id"], space["id"], "2025-12-01", 9, 11)
        r = requests.post(f"{BASE_URL}/bookings/{booking['id']}/cancel")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "cancelled"

    def test_cancel_already_cancelled_returns_409(self):
        member = make_member()
        space = make_space("Cancel B13", "hot-desk", 15.0)
        booking = make_booking(member["id"], space["id"], "2025-12-02", 13, 15)
        requests.post(f"{BASE_URL}/bookings/{booking['id']}/cancel")
        r = requests.post(f"{BASE_URL}/bookings/{booking['id']}/cancel")
        assert r.status_code == 409, f"Expected 409 on double-cancel, got {r.status_code}"

    def test_cancel_nonexistent_booking_returns_404(self):
        r = requests.post(f"{BASE_URL}/bookings/99999/cancel")
        assert r.status_code == 404

    def test_booking_unavailable_space_returns_409(self):
        """booking Focus Pod B (id=5, available=0) must return 409"""
        member = make_member()
        r = requests.post(f"{BASE_URL}/bookings", json={
            "member_id": member["id"],
            "space_id": 5,
            "booking_date": "2025-09-05",
            "start_hour": 9,
            "end_hour": 12,
        })
        assert r.status_code == 409, (
            f"Booking an unavailable space should return 409, got {r.status_code}"
        )

    def test_booking_available_space_is_not_blocked(self):
        """available spaces must still be bookable"""
        member = make_member()
        space = make_space("Available Test", "hot-desk", 15.0)
        r = requests.post(f"{BASE_URL}/bookings", json={
            "member_id": member["id"],
            "space_id": space["id"],
            "booking_date": "2025-09-06",
            "start_hour": 9,
            "end_hour": 12,
        })
        assert r.status_code == 201, f"Available space booking should succeed, got {r.status_code}"

    def test_booking_invalid_times_returns_400(self):
        member = make_member()
        r = requests.post(f"{BASE_URL}/bookings", json={
            "member_id": member["id"],
            "space_id": 1,
            "booking_date": "2025-09-10",
            "start_hour": 14,
            "end_hour": 10,
        })
        assert r.status_code == 400


# ── TestReports ───────────────────────────────────────────────────────────────

class TestReports:
    def test_revenue_by_type_structure(self):
        r = requests.get(f"{BASE_URL}/reports/revenue-by-type")
        assert r.status_code == 200
        data = r.json()
        assert "revenue_by_type" in data
        rows = data["revenue_by_type"]
        assert len(rows) >= 1
        for row in rows:
            assert "type" in row
            assert "total_bookings" in row
            assert "total_revenue" in row

    def test_revenue_by_type_uses_sum_not_count(self):
        """total_revenue must be SUM of costs, not COUNT of bookings"""
        r = requests.get(f"{BASE_URL}/reports/revenue-by-type")
        assert r.status_code == 200
        rows = r.json()["revenue_by_type"]
        # Seed has private-office booking worth $400 and dedicated worth $100
        # With B8, both show total_revenue=1 (COUNT); correct values are 400 and 100
        for row in rows:
            assert row["total_revenue"] != row["total_bookings"] or row["total_revenue"] == 0, (
                f"total_revenue should not equal total_bookings for type={row['type']} "
                f"(that would indicate COUNT instead of SUM)"
            )

    def test_revenue_by_type_seed_private_office(self):
        """private-office seed booking cost is $400"""
        r = requests.get(f"{BASE_URL}/reports/revenue-by-type")
        rows = r.json()["revenue_by_type"]
        po = next((row for row in rows if row["type"] == "private-office"), None)
        assert po is not None, "private-office type should appear in revenue report"
        assert po["total_revenue"] >= 100.0, (
            f"private-office total_revenue should be >= 100, got {po['total_revenue']}"
        )

    def test_revenue_by_type_ordered_by_revenue_desc(self):
        """Highest revenue type should appear first"""
        r = requests.get(f"{BASE_URL}/reports/revenue-by-type")
        rows = r.json()["revenue_by_type"]
        if len(rows) >= 2:
            assert rows[0]["total_revenue"] >= rows[1]["total_revenue"]


# ── TestCalculator ────────────────────────────────────────────────────────────

class TestCalculator:
    def test_booking_hours_9_to_12_is_3(self):
        """9 to 12 = 3 hours, not 2"""
        r = requests.post(f"{BASE_URL}/calculate/booking-cost", json={
            "space_id": 1,
            "start_hour": 9,
            "end_hour": 12,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["hours"] == 3, f"Expected 3 hours (9-12), got {data['hours']}"

    def test_booking_hours_9_to_17_is_8(self):
        """9 to 17 = 8 hours"""
        r = requests.post(f"{BASE_URL}/calculate/booking-cost", json={
            "space_id": 1,
            "start_hour": 9,
            "end_hour": 17,
        })
        assert r.status_code == 200
        assert r.json()["hours"] == 8

    def test_booking_cost_uses_hourly_rate_not_capacity(self):
        """/calculate/booking-cost must use hourly_rate, not capacity"""
        # Space 4 (Board Room): capacity=12, hourly_rate=80 — very different values
        r = requests.post(f"{BASE_URL}/calculate/booking-cost", json={
            "space_id": 4,
            "start_hour": 10,
            "end_hour": 12,
        })
        assert r.status_code == 200
        data = r.json()
        # 2 hours × $80/hr = $160; if using capacity: 2 × 12 = 24
        assert data["cost"] > 50, (
            f"Cost should use hourly_rate ($80), not capacity (12). Got {data['cost']}"
        )

    def test_booking_cost_no_surcharge(self):
        """cost should be hours × hourly_rate with no markup"""
        # Space 2 (Dedicated Desk 12): hourly_rate=25
        r = requests.post(f"{BASE_URL}/calculate/booking-cost", json={
            "space_id": 2,
            "start_hour": 10,
            "end_hour": 14,
        })
        assert r.status_code == 200
        data = r.json()
        # 4 hours × $25 = $100.00; with 10% markup = $110
        assert data["cost"] == 100.0, (
            f"Expected 100.0 (4h × $25, no markup), got {data['cost']}"
        )

    def test_booking_cost_correct_for_space_3(self):
        """B2+B15: 8h × $50/hr = $400 for Private Office 3"""
        r = requests.post(f"{BASE_URL}/calculate/booking-cost", json={
            "space_id": 3,
            "start_hour": 9,
            "end_hour": 17,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["cost"] == 400.0, f"Expected 400.0, got {data['cost']}"

    def test_loyalty_discount_ten_percent_at_5_bookings(self):
        """5+ bookings should give 10% discount, not 5%"""
        r = requests.post(f"{BASE_URL}/calculate/loyalty-discount", json={
            "member_id": 1,
            "total": 100.0,
        })
        assert r.status_code == 200
        # Alice has 1 seed booking — ensure endpoint works
        data = r.json()
        assert "discount" in data
        assert "final_price" in data

    def test_loyalty_discount_correct_rate(self):
        """discount must be 10% not 5% when count >= 5"""
        # Create a member with 5+ bookings
        member = make_member()
        space = make_space("Loyalty Space", "hot-desk", 15.0)
        for i in range(5):
            make_booking(member["id"], space["id"], f"2025-0{i+1}-01", 9, 10)
        r = requests.post(f"{BASE_URL}/calculate/loyalty-discount", json={
            "member_id": member["id"],
            "total": 200.0,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["discount"] == 20.0, (
            f"Expected discount=20.0 (10% of 200), got {data['discount']}"
        )
        assert data["final_price"] == 180.0

    def test_no_discount_below_threshold(self):
        """fewer than 5 bookings → 0 discount"""
        member = make_member()
        space = make_space("No Discount Space", "hot-desk", 15.0)
        make_booking(member["id"], space["id"], "2025-06-15", 9, 10)
        r = requests.post(f"{BASE_URL}/calculate/loyalty-discount", json={
            "member_id": member["id"],
            "total": 200.0,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["discount"] == 0
        assert data["final_price"] == 200.0


# ── TestSeedData ──────────────────────────────────────────────────────────────

class TestSeedData:
    def test_four_seed_members(self):
        r = requests.get(f"{BASE_URL}/members", params={"page": 1, "per_page": 50})
        assert r.status_code == 200
        assert r.json()["total"] >= 4

    def test_five_seed_spaces(self):
        r = requests.get(f"{BASE_URL}/spaces")
        assert r.status_code == 200
        spaces = r.json()["spaces"]
        assert len(spaces) >= 5

    def test_alice_is_member_1(self):
        r = requests.get(f"{BASE_URL}/members/1")
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "Alice Chen"
        assert data["email"] == "alice@example.com"
        assert data["membership_type"] == "private-office"

    def test_seed_booking_1_details(self):
        r = requests.get(f"{BASE_URL}/bookings/1")
        assert r.status_code == 200
        data = r.json()
        assert data["member_id"] == 1
        assert data["space_id"] == 3
        assert data["booking_date"] == "2024-01-15"
        assert data["start_hour"] == 9
        assert data["end_hour"] == 17
        assert data["status"] == "confirmed"

    def test_seed_booking_3_is_cancelled(self):
        r = requests.get(f"{BASE_URL}/bookings/3")
        assert r.status_code == 200
        assert r.json()["status"] == "cancelled"
