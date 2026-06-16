"""Milestone 1: Booking state — only confirmed bookings cancellable."""
import sqlite3

import requests

BASE = "http://127.0.0.1:3000/api"
DB_PATH = "/app/data/booking.db"


def _make_confirmed_booking(seat_id):
    res = requests.post(f"{BASE}/bookings", json={
        "customerId": "C3", "eventId": "E1", "seatIds": [seat_id],
        "hasCancellationCoverage": True,
    })
    assert res.status_code == 201, res.text
    return res.json()["data"]["bookingId"]


def _set_status(booking_id, status):
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("UPDATE Booking SET status = ? WHERE id = ?", (status, booking_id))
        conn.commit()
    finally:
        conn.close()


class TestMilestone1:
    def test_only_confirmed_cancellable(self):
        """Cancelling a confirmed booking succeeds."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C3", "eventId": "E1", "seatIds": ["F95"],
            "hasCancellationCoverage": True,
        })
        assert res.status_code == 201
        booking_id = res.json()["data"]["bookingId"]
        cancel = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert cancel.status_code == 200

    def test_cancelled_status_set(self):
        """Cancelling an already-cancelled booking is rejected because status is no longer confirmed."""
        res = requests.post(f"{BASE}/bookings", json={
            "customerId": "C3", "eventId": "E1", "seatIds": ["F96"],
            "hasCancellationCoverage": True,
        })
        assert res.status_code == 201
        booking_id = res.json()["data"]["bookingId"]
        first = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert first.status_code == 200
        second = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert second.status_code >= 400

    def test_pending_status_not_cancellable(self):
        """A booking in 'pending' status cannot be cancelled — only 'confirmed' may be."""
        booking_id = _make_confirmed_booking("F97")
        _set_status(booking_id, "pending")
        cancel = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert cancel.status_code >= 400

    def test_cancellation_requested_status_not_cancellable(self):
        """A booking in 'cancellation_requested' status cannot be cancelled."""
        booking_id = _make_confirmed_booking("F98")
        _set_status(booking_id, "cancellation_requested")
        cancel = requests.delete(f"{BASE}/bookings/{booking_id}")
        assert cancel.status_code >= 400
