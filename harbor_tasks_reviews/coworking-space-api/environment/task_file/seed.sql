-- Members
INSERT INTO members (name, email, membership_type, monthly_rate, active) VALUES
  ('Alice Chen', 'alice@example.com', 'private-office', 799.00, 1),
  ('Bob Martinez', 'bob@example.com', 'dedicated', 499.00, 1),
  ('Carol White', 'carol@example.com', 'hot-desk', 299.00, 1),
  ('David Kim', 'david@example.com', 'dedicated', 499.00, 0);

-- Spaces
INSERT INTO spaces (name, type, capacity, hourly_rate, available) VALUES
  ('Focus Pod A', 'hot-desk', 1, 15.00, 1),
  ('Dedicated Desk 12', 'dedicated', 1, 25.00, 1),
  ('Private Office 3', 'private-office', 4, 50.00, 1),
  ('Board Room', 'conference-room', 12, 80.00, 1),
  ('Focus Pod B', 'hot-desk', 1, 15.00, 0);

-- Bookings
-- Booking 1: Alice, Private Office 3, 2024-01-15 09:00-17:00 (8h × $50 = $400)
-- Booking 2: Bob, Dedicated Desk 12, 2024-01-15 10:00-14:00 (4h × $25 = $100)
-- Booking 3: Carol, Focus Pod A, 2024-01-16 08:00-12:00 (cancelled)
INSERT INTO bookings (member_id, space_id, booking_date, start_hour, end_hour, total_cost, status) VALUES
  (1, 3, '2024-01-15', 9, 17, 400.00, 'confirmed'),
  (2, 2, '2024-01-15', 10, 14, 100.00, 'confirmed'),
  (3, 1, '2024-01-16', 8, 12, 60.00, 'cancelled');
