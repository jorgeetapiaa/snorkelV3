CREATE TABLE IF NOT EXISTS waitlist (
  id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES customers(id),
  event_id TEXT NOT NULL REFERENCES events(id),
  loyalty_tier TEXT NOT NULL DEFAULT 'standard',
  position INTEGER NOT NULL,
  joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(customer_id, event_id)
);

CREATE INDEX idx_waitlist_event_position ON waitlist(event_id, position);
