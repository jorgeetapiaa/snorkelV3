"""Milestone 2: Refund policy — coverage required for refund eligibility."""
import requests

BASE = "http://127.0.0.1:3000/api"


class TestMilestone2:
    def test_coverage_grants_refund(self):
        """Cancelling a booking with coverage should return a refund amount greater than zero."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C5", "eventId": "E1", "seatIds": ["F110"],
            "hasCancellationCoverage": True,
        })
        assert res.status_code == 201
        data = res.json()["data"]
        assert "bookingId" in data, f"Booking response must include bookingId, got: {data}"
        booking_id = data["bookingId"]
        cancel = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert cancel.status_code == 200
        cancel_data = cancel.json()["data"]
        assert "bookingId" in cancel_data, f"Cancel response must include bookingId, got: {cancel_data}"
        assert cancel_data["refundAmount"] > 0

    def test_no_coverage_rejected(self):
        """Cancelling a booking without coverage should be rejected with a coverage-related error."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C5", "eventId": "E1", "seatIds": ["F111"],
            "hasCancellationCoverage": False,
        })
        assert res.status_code == 201
        booking_id = res.json()["data"]["bookingId"]
        cancel = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert cancel.status_code == 422
        error_msg = cancel.json().get("error", {}).get("message", "")
        assert "coverage" in error_msg.lower(), f"Rejection must mention 'coverage', got: {error_msg}"

    def test_no_coverage_seat_not_released(self):
        """When cancellation is rejected for missing coverage, the seat must remain booked."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C5", "eventId": "E1", "seatIds": ["F112"],
            "hasCancellationCoverage": False,
        })
        assert res.status_code == 201
        cancel = requests.delete(f"{BASE}/bookings/{res.json()['data']['bookingId']}")
        assert cancel.status_code == 422
        rebooking = requests.post(f"{BASE}/bookings", json={
            "customerId": "C4", "eventId": "E1", "seatIds": ["F112"],
            "hasCancellationCoverage": True,
        })
        assert rebooking.status_code != 201

    def test_no_coverage_booking_status_unchanged(self):
        """When cancellation is rejected for missing coverage, the booking must stay in confirmed status."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C5", "eventId": "E1", "seatIds": ["F113"],
            "hasCancellationCoverage": False,
        })
        assert res.status_code == 201
        booking_id = res.json()["data"]["bookingId"]
        cancel1 = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert cancel1.status_code == 422
        cancel2 = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert cancel2.status_code == 422
        assert "coverage" in cancel2.json().get("error", {}).get("message", "").lower()
