-- detect-invalid-rows/db-init/init.sql  

CREATE TABLE users (
    user_id    SERIAL PRIMARY KEY,
    created_at TIMESTAMP NOT NULL,
    deleted_at TIMESTAMP NULL
);

CREATE TABLE payments (
    payment_id   SERIAL PRIMARY KEY,
    user_id      INTEGER NOT NULL,
    order_id     INTEGER NOT NULL,
    amount       NUMERIC(12,2) NOT NULL,
    currency     TEXT NOT NULL,
    status       TEXT NOT NULL,
    paid_at      TIMESTAMP NULL,
    cancelled_at TIMESTAMP NULL
);

-- Users
INSERT INTO users (created_at, deleted_at) VALUES
  ('2025-01-01 00:00:00', NULL),                -- user_id = 1 (active)
  ('2025-01-01 00:00:00', '2025-01-10 00:00:00'), -- user_id = 2 (deleted on 10th)
  ('2025-01-01 00:00:00', NULL);                -- user_id = 3 (active)

-- Payments 
INSERT INTO payments
(user_id, order_id, amount, currency, status, paid_at, cancelled_at) VALUES
  -- 1: valid PAID
  (1, 100, 10000, 'KRW', 'PAID', '2025-01-02 10:00:00', NULL),
  -- 2: valid PENDING
  (1, 101,  5000, 'KRW', 'PENDING', NULL, NULL),
  -- 3: invalid status
  (1, 102,  7000, 'KRW', 'DONE', '2025-01-03 10:00:00', NULL),

  -- 4: PAID but no paid_at (INCONSISTENT_TIMESTAMPS)
  (1, 103,  8000, 'KRW', 'PAID', NULL, NULL),

  -- 5: CANCELLED but no cancelled_at (INCONSISTENT_TIMESTAMPS)
  (1, 104,     0, 'KRW', 'CANCELLED', NULL, NULL),

  -- 6: PAID with cancelled_at also set (INCONSISTENT_TIMESTAMPS)
  (1, 105,  9000, 'KRW', 'PAID', '2025-01-04 09:00:00', '2025-01-05 09:00:00'),

  -- 7: PAID with amount <= 0 (INVALID_AMOUNT)
  (1, 106,     0, 'KRW', 'PAID', '2025-01-06 09:00:00', NULL),

  -- 8: CANCELLED with amount <> 0 (INVALID_AMOUNT)
  (1, 107,  3000, 'KRW', 'CANCELLED', '2025-01-07 09:00:00', '2025-01-07 10:00:00'),

  -- 9,10: duplicate PAID for same (user, order)
  (1, 108,  4000, 'KRW', 'PAID', '2025-01-08 09:00:00', NULL),
  (1, 108,  4000, 'KRW', 'PAID', '2025-01-08 09:05:00', NULL),

  -- 11: user 2 (deleted on 10th), PAID before deletion (valid)
  (2, 200,  6000, 'KRW', 'PAID', '2025-01-05 10:00:00', NULL),

  -- 12: user 2, PAID after deletion (AFTER_USER_DELETED)
  (2, 201,  7000, 'KRW', 'PAID', '2025-01-11 10:00:00', NULL),

  -- 13: user 3, PENDING but paid_at set (INCONSISTENT_TIMESTAMPS)
  (3, 300,  8000, 'KRW', 'PENDING', '2025-01-03 12:00:00', NULL);

