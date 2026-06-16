CREATE TABLE IF NOT EXISTS price_locks (
  id TEXT PRIMARY KEY,
  booking_id TEXT NOT NULL REFERENCES bookings(id),
  subtotal REAL NOT NULL,
  group_discount REAL NOT NULL DEFAULT 0,
  loyalty_discount REAL NOT NULL DEFAULT 0,
  tax REAL NOT NULL DEFAULT 0,
  total REAL NOT NULL,
  locked_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_price_locks_booking ON price_locks(booking_id);
