import os
from datetime import datetime, timedelta

import requests

BASE = "http://localhost:8080/api"


class TestBuildArtifact:
    def test_server_binary_exists(self):
        """Verify the server binary was built at the expected path."""
        assert os.path.isfile("/app/server")


class TestHealth:
    def test_health_status(self):
        """GET /api/health returns 200 with JSON status ok."""
        r = requests.get(f"{BASE}/health")
        assert r.status_code == 200
        assert r.headers["Content-Type"].startswith("application/json")
        assert r.json()["status"] == "ok"


class TestListNotarys:
    def test_default_page_returns_first_ten(self):
        """Default listing returns the first 10 items ordered by ID."""
        r = requests.get(f"{BASE}/notaries")
        assert r.status_code == 200
        assert r.headers["Content-Type"].startswith("application/json")
        data = r.json()
        assert "notaries" in data
        assert len(data["notaries"]) == 10
        assert data["notaries"][0]["id"] == 1
        assert data["notaries"][9]["id"] == 10

    def test_pagination_page_one(self):
        """page=1&limit=5 returns items with IDs 1-5."""
        r = requests.get(f"{BASE}/notaries?page=1&limit=5")
        data = r.json()
        assert len(data["notaries"]) == 5
        assert data["notaries"][0]["id"] == 1
        assert data["notaries"][4]["id"] == 5

    def test_pagination_page_two(self):
        """page=2&limit=5 returns items with IDs 6-10."""
        r = requests.get(f"{BASE}/notaries?page=2&limit=5")
        data = r.json()
        assert len(data["notaries"]) == 5
        assert data["notaries"][0]["id"] == 6
        assert data["notaries"][4]["id"] == 10

    def test_pagination_page_three(self):
        """page=3&limit=5 returns items starting at ID 11."""
        r = requests.get(f"{BASE}/notaries?page=3&limit=5")
        data = r.json()
        assert len(data["notaries"]) == 5
        assert data["notaries"][0]["id"] == 11

    def test_filter_by_doc_category(self):
        """Filtering by doc_category=Real Estate returns exactly 3 items."""
        r = requests.get(f"{BASE}/notaries?doc_category=Real Estate&limit=50")
        data = r.json()
        assert len(data["notaries"]) == 3
        assert all(p["doc_category"] == "Real Estate" for p in data["notaries"])

    def test_search_substring_match(self):
        """Searching for 'Park' finds items via substring match."""
        r = requests.get(f"{BASE}/notaries?search=Park")
        data = r.json()
        assert len(data["notaries"]) >= 1
        assert any("Park" in p["name"] for p in data["notaries"])

    def test_search_partial_term(self):
        """Searching for 'Oscar' finds items via substring match."""
        r = requests.get(f"{BASE}/notaries?search=Oscar")
        data = r.json()
        assert len(data["notaries"]) >= 1
        assert any("Oscar" in p["name"] for p in data["notaries"])

    def test_search_no_results(self):
        """Searching for a non-existent term returns empty list."""
        r = requests.get(f"{BASE}/notaries?search=Nonexistent12345")
        data = r.json()
        assert len(data["notaries"]) == 0

    def test_json_fields(self):
        """JSON contains all fields from api_contract.json."""
        r = requests.get(f"{BASE}/notaries?limit=1")
        data = r.json()
        item = data["notaries"][0]
        for f in ["id","name","commission_no","doc_category","service_fee","available_slots","years_commissioned","created_at","updated_at"]:
            assert f in item
        assert "max_daily_slots" in item

    def test_pagination_metadata(self):
        """Response includes page and limit fields."""
        r = requests.get(f"{BASE}/notaries?page=2&limit=5")
        data = r.json()
        assert data["page"] == 2
        assert data["limit"] == 5


class TestGetNotary:
    def test_get_existing(self):
        """GET /api/notaries/1 returns the first seeded item."""
        r = requests.get(f"{BASE}/notaries/1")
        assert r.status_code == 200
        assert r.headers["Content-Type"].startswith("application/json")
        data = r.json()
        assert data["id"] == 1
        assert data["name"] == "Helen Park"
        assert "available_slots" in data

    def test_get_nonexistent(self):
        """GET for non-existent ID returns 404."""
        r = requests.get(f"{BASE}/notaries/9999")
        assert r.status_code == 404
        assert r.headers["Content-Type"].startswith("application/json")


class TestCreateNotary:
    def test_create_returns_201(self):
        """POST /api/notaries returns 201 with created JSON."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "TEST-001", "name": "Test Item", "doc_category": "Testing",
            "service_fee": 42.00,
            "max_daily_slots": 25, "years_commissioned": 5,
        })
        assert r.status_code == 201
        assert r.headers["Content-Type"].startswith("application/json")
        data = r.json()
        assert data["name"] == "Test Item"
        assert data["available_slots"] == 25

    def test_create_missing_fields(self):
        """POST with missing required fields returns 400."""
        r = requests.post(f"{BASE}/notaries", json={"name": ""})
        assert r.status_code == 400
        assert r.headers["Content-Type"].startswith("application/json")

    def test_create_duplicate_commission_no(self):
        """POST with duplicate commission_no returns 409."""
        requests.post(f"{BASE}/notaries", json={
            "commission_no": "DUP-001", "name": "Dup A", "doc_category": "Dup", "service_fee": 10.00,
        })
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "DUP-001", "name": "Dup B", "doc_category": "Dup", "service_fee": 15.00,
        })
        assert r.status_code == 409
        assert r.headers["Content-Type"].startswith("application/json")


class TestUpdateNotary:
    def test_partial_update_preserves_fields(self):
        """PUT with only name preserves other fields."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "UPD-001", "name": "Update Target", "doc_category": "TestCat",
            "service_fee": 99.00, "max_daily_slots": 50, "years_commissioned": 10,
        })
        pid = r.json()["id"]
        r = requests.put(f"{BASE}/notaries/{pid}", json={"name": "Updated Target"})
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "Updated Target"
        assert data["doc_category"] == "TestCat"
        assert data["service_fee"] == 99.00
        assert data["max_daily_slots"] == 50

    def test_update_nonexistent(self):
        """PUT for non-existent ID returns 404."""
        r = requests.put(f"{BASE}/notaries/9999", json={"name": "X"})
        assert r.status_code == 404
        assert r.headers["Content-Type"].startswith("application/json")


class TestDeleteNotary:
    def test_delete_returns_204(self):
        """DELETE returns 204 No Content with empty body."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "DEL-001", "name": "To Delete", "doc_category": "Temp", "service_fee": 5.00,
        })
        pid = r.json()["id"]
        r = requests.delete(f"{BASE}/notaries/{pid}")
        assert r.status_code == 204
        assert r.content == b"" or r.text.strip() == ""

    def test_delete_nonexistent(self):
        """DELETE for non-existent ID returns 404."""
        r = requests.delete(f"{BASE}/notaries/9999")
        assert r.status_code == 404
        assert r.headers["Content-Type"].startswith("application/json")

    def test_delete_confirmed_gone(self):
        """After DELETE, GET returns 404."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "DEL-002", "name": "Also Delete", "doc_category": "Temp", "service_fee": 7.00,
        })
        pid = r.json()["id"]
        requests.delete(f"{BASE}/notaries/{pid}")
        r = requests.get(f"{BASE}/notaries/{pid}")
        assert r.status_code == 404


class TestCreateAppointment:
    def test_create_success(self):
        """POST /api/appointments creates a transaction, decrements availability, returns 201."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "TXN-TEST-001", "name": "Txn Test Item", "doc_category": "TxnTest",
            "service_fee": 20.00, "max_daily_slots": 50,
        })
        pid = r.json()["id"]
        r = requests.post(f"{BASE}/appointments", json={
            "notary_id": pid, "client_name": "Test User", "units": 3,
        })
        assert r.status_code == 201
        assert r.headers["Content-Type"].startswith("application/json")
        data = r.json()
        assert data["status"] == "active"
        assert data["notary_name"] == "Txn Test Item", (
            f"newly-created appointment must include the joined notary name; "
            f"expected 'Txn Test Item', got {data['notary_name']!r}"
        )
        assert data["client_name"] == "Test User"
        assert data["units"] == 3
        # Re-fetch via single GET and confirm joined name is consistent there too.
        oid = data["id"]
        single = requests.get(f"{BASE}/appointments/{oid}").json()
        assert single["notary_name"] == "Txn Test Item"
        r = requests.get(f"{BASE}/notaries/{pid}")
        assert r.json()["available_slots"] == 47

    def test_due_date_is_5_days(self):
        """Due date is approximately 5 days from now."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "DUE-001", "name": "Due Date Test", "doc_category": "DueTest",
            "service_fee": 15.00, "max_daily_slots": 10,
        })
        pid = r.json()["id"]
        r = requests.post(f"{BASE}/appointments", json={
            "notary_id": pid, "client_name": "Due Tester", "units": 1,
        })
        data = r.json()
        due = datetime.strptime(data["due_date"], "%Y-%m-%d")
        expected = datetime.now() + timedelta(days=5)
        assert abs((due - expected).days) <= 1

    def test_last_stock_succeeds(self):
        """Using the last available stock succeeds."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "LAST-001", "name": "Last Stock", "doc_category": "LastTest",
            "service_fee": 10.00, "max_daily_slots": 2,
        })
        pid = r.json()["id"]
        r = requests.post(f"{BASE}/appointments", json={
            "notary_id": pid, "client_name": "Last User", "units": 2,
        })
        assert r.status_code == 201
        r = requests.get(f"{BASE}/notaries/{pid}")
        assert r.json()["available_slots"] == 0

    def test_insufficient_stock_fails(self):
        """Requesting more than available returns 409."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "NOSTOCK-001", "name": "No Stock", "doc_category": "NoTest",
            "service_fee": 10.00, "max_daily_slots": 2,
        })
        pid = r.json()["id"]
        requests.post(f"{BASE}/appointments", json={
            "notary_id": pid, "client_name": "First User", "units": 2,
        })
        r = requests.post(f"{BASE}/appointments", json={
            "notary_id": pid, "client_name": "Second User", "units": 1,
        })
        assert r.status_code == 409
        assert r.headers["Content-Type"].startswith("application/json")

    def test_missing_fields(self):
        """POST with missing fields returns 400."""
        r = requests.post(f"{BASE}/appointments", json={"notary_id": 1})
        assert r.status_code == 400
        assert r.headers["Content-Type"].startswith("application/json")


SEED_APPOINTMENTS_STATUS = {1: 'active', 2: 'active', 3: 'active', 4: 'returned', 5: 'active'}
SEED_APPOINTMENTS_JOINED_NAME = {1: 'Helen Park', 2: 'Helen Park', 3: 'Karl Reeves', 4: 'Oscar Lim', 5: 'Sven Holm'}


class TestGetAppointment:
    def test_get_includes_resource_name(self):
        """GET /api/appointments/1 includes notary_name equal to the actual seeded notary name."""
        r = requests.get(f"{BASE}/appointments/1")
        assert r.status_code == 200
        assert r.headers["Content-Type"].startswith("application/json")
        data = r.json()
        assert data["id"] == 1
        assert data["notary_name"] == 'Helen Park'

    def test_get_nonexistent(self):
        """GET for non-existent ID returns 404."""
        r = requests.get(f"{BASE}/appointments/9999")
        assert r.status_code == 404
        assert r.headers["Content-Type"].startswith("application/json")


class TestListAppointments:
    def test_list_all_statuses_present(self):
        """GET /api/appointments must return every seeded appointment with its original status."""
        r = requests.get(f"{BASE}/appointments?limit=100")
        assert r.status_code == 200
        assert r.headers["Content-Type"].startswith("application/json")
        data = r.json()
        assert "appointments" in data
        items_by_id = {item["id"]: item for item in data["appointments"]}
        for txn_id, expected_status in SEED_APPOINTMENTS_STATUS.items():
            assert txn_id in items_by_id, (
                f"Seeded appointment id={txn_id} (status={expected_status}) "
                f"missing from list response"
            )
            assert items_by_id[txn_id]["status"] == expected_status, (
                f"id={txn_id} status expected {expected_status}, "
                f"got {items_by_id[txn_id]['status']}"
            )

    def test_list_joined_names_correct(self):
        """Each row in the list must carry the notary_name joined from the actual notaries table."""
        r = requests.get(f"{BASE}/appointments?limit=100")
        data = r.json()
        items_by_id = {item["id"]: item for item in data["appointments"]}
        for txn_id, expected_name in SEED_APPOINTMENTS_JOINED_NAME.items():
            assert txn_id in items_by_id
            assert items_by_id[txn_id]["notary_name"] == expected_name, (
                f"id={txn_id} notary_name expected {expected_name!r}, "
                f"got {items_by_id[txn_id]['notary_name']!r}"
            )


class TestReturnAppointment:
    def test_return_restores_units(self):
        """Returning restores available_slots."""
        r = requests.post(f"{BASE}/notaries", json={
            "commission_no": "RET-001", "name": "Return Test", "doc_category": "RetTest",
            "service_fee": 30.00, "max_daily_slots": 100,
        })
        pid = r.json()["id"]
        r = requests.post(f"{BASE}/appointments", json={
            "notary_id": pid, "client_name": "Return Tester", "units": 5,
        })
        rid = r.json()["id"]
        r = requests.get(f"{BASE}/notaries/{pid}")
        assert r.json()["available_slots"] == 95
        r = requests.patch(f"{BASE}/appointments/{rid}/return")
        assert r.status_code == 200
        assert r.json()["status"] == "returned"
        r = requests.get(f"{BASE}/notaries/{pid}")
        assert r.json()["available_slots"] == 100

    def test_return_already_returned(self):
        """Returning already-returned returns 409."""
        r = requests.patch(f"{BASE}/appointments/4/return")
        assert r.status_code == 409
        assert r.headers["Content-Type"].startswith("application/json")

    def test_return_nonexistent(self):
        """Returning non-existent returns 404."""
        r = requests.patch(f"{BASE}/appointments/9999/return")
        assert r.status_code == 404
        assert r.headers["Content-Type"].startswith("application/json")


class TestEndpointCoverage:
    def test_all_endpoints_respond(self):
        """Every documented endpoint must not return 405."""
        checks = [
            ("GET", f"{BASE}/health"),
            ("GET", f"{BASE}/notaries"),
            ("GET", f"{BASE}/notaries/1"),
            ("POST", f"{BASE}/notaries"),
            ("PUT", f"{BASE}/notaries/9998"),
            ("DELETE", f"{BASE}/notaries/9998"),
            ("GET", f"{BASE}/appointments"),
            ("GET", f"{BASE}/appointments/1"),
            ("POST", f"{BASE}/appointments"),
            ("PATCH", f"{BASE}/appointments/9998/return"),
        ]
        for method, url in checks:
            r = requests.request(method, url, json={} if method in ("POST","PUT","PATCH") else None)
            assert r.status_code != 405

    def test_no_extra_endpoints(self):
        """Unknown paths must return 404 or 405."""
        r = requests.get(f"{BASE}/unknown")
        assert r.status_code in (404, 405)

    def test_txn_json_fields(self):
        """Transaction JSON contains all contract fields."""
        r = requests.get(f"{BASE}/appointments/1")
        assert r.status_code == 200
        data = r.json()
        for f in ["id", "notary_id", "notary_name", "client_name", "status", "created_at", "units", "due_date"]:
            assert f in data
