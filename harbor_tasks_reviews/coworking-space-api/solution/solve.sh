#!/usr/bin/env bash
set -euo pipefail

# Kill running server
pkill -f "server.js" 2>/dev/null || true
pkill -f "node" 2>/dev/null || true
sleep 1

# ── Fix calculator.js ─────────────────────────────────────────────────────────
cat > /app/calculator.js << 'JSEOF'
'use strict';

function computeBookingHours(startHour, endHour) {
  return endHour - startHour;
}

function computeBookingCost(hourlyRate, hours) {
  return Math.round(hourlyRate * hours * 100) / 100;
}

function computeLoyaltyDiscount(total, bookingCount) {
  if (bookingCount >= 5) {
    return Math.round(total * 0.10 * 100) / 100;
  }
  return 0;
}

module.exports = { computeBookingHours, computeBookingCost, computeLoyaltyDiscount };
JSEOF

# ── Fix database.js ───────────────────────────────────────────────────────────
cat > /app/database.js << 'JSEOF'
'use strict';

const Database = require('better-sqlite3');
const { computeBookingCost, computeBookingHours } = require('./calculator');
const { DB_PATH } = require('./config');

function getDb() {
  const db = new Database(DB_PATH);
  db.pragma('journal_mode = WAL');
  db.pragma('foreign_keys = ON');
  return db;
}

function initDb() {
  const fs = require('fs');
  if (fs.existsSync(DB_PATH)) return;
  const db = getDb();
  const schema = fs.readFileSync('/app/schema.sql', 'utf8');
  const seed = fs.readFileSync('/app/seed.sql', 'utf8');
  db.exec(schema);
  db.exec(seed);
  db.close();
}

// ── Members ──────────────────────────────────────────────────────────────────

function listMembers(page, perPage) {
  const offset = (page - 1) * perPage;
  const db = getDb();
  const members = db.prepare('SELECT * FROM members ORDER BY id LIMIT ? OFFSET ?').all(perPage, offset);
  const total = db.prepare('SELECT COUNT(*) as count FROM members').get().count;
  db.close();
  return { members, total };
}

function getMember(memberId) {
  const db = getDb();
  const row = db.prepare('SELECT * FROM members WHERE id = ?').get(memberId);
  db.close();
  return row || null;
}

function createMember(name, email, membershipType, monthlyRate) {
  const db = getDb();
  const stmt = db.prepare(
    'INSERT INTO members (name, email, membership_type, monthly_rate) VALUES (?, ?, ?, ?)'
  );
  const result = stmt.run(name, email, membershipType || 'hot-desk', monthlyRate || 299.00);
  const row = db.prepare('SELECT * FROM members WHERE id = ?').get(result.lastInsertRowid);
  db.close();
  return row;
}

function deleteMember(memberId) {
  const db = getDb();
  db.prepare('DELETE FROM members WHERE id = ?').run(memberId);
  db.close();
}

function memberHasBookings(memberId) {
  const db = getDb();
  const row = db.prepare('SELECT COUNT(*) as count FROM bookings WHERE member_id = ?').get(memberId);
  db.close();
  return row.count > 0;
}

function getMemberBookings(memberId) {
  const db = getDb();
  const rows = db.prepare('SELECT * FROM bookings WHERE member_id = ? ORDER BY id').all(memberId);
  db.close();
  return rows;
}

// ── Spaces ────────────────────────────────────────────────────────────────────

function listSpaces(available) {
  const db = getDb();
  let rows;
  if (available !== undefined) {
    rows = db.prepare('SELECT * FROM spaces WHERE available = ? ORDER BY id').all(available ? 1 : 0);
  } else {
    rows = db.prepare('SELECT * FROM spaces ORDER BY id').all();
  }
  db.close();
  return rows;
}

function getSpace(spaceId) {
  const db = getDb();
  const row = db.prepare('SELECT * FROM spaces WHERE id = ?').get(spaceId);
  db.close();
  return row || null;
}

function createSpace(name, type, capacity, hourlyRate) {
  const db = getDb();
  const stmt = db.prepare(
    'INSERT INTO spaces (name, type, capacity, hourly_rate) VALUES (?, ?, ?, ?)'
  );
  const result = stmt.run(name, type, capacity || 1, hourlyRate);
  const row = db.prepare('SELECT * FROM spaces WHERE id = ?').get(result.lastInsertRowid);
  db.close();
  return row;
}

// ── Bookings ──────────────────────────────────────────────────────────────────

function isSlotConflict(spaceId, bookingDate, startHour, endHour) {
  const db = getDb();
  const row = db.prepare(
    `SELECT COUNT(*) as count FROM bookings
     WHERE space_id = ? AND booking_date = ? AND status = 'confirmed'
     AND start_hour < ? AND end_hour > ?`
  ).get(spaceId, bookingDate, endHour, startHour);
  db.close();
  return row.count > 0;
}

function createBooking(memberId, spaceId, bookingDate, startHour, endHour) {
  const space = getSpace(spaceId);
  const hours = computeBookingHours(startHour, endHour);
  const totalCost = computeBookingCost(space.hourly_rate, hours);
  const db = getDb();
  const stmt = db.prepare(
    'INSERT INTO bookings (member_id, space_id, booking_date, start_hour, end_hour, total_cost) VALUES (?, ?, ?, ?, ?, ?)'
  );
  const result = stmt.run(memberId, spaceId, bookingDate, startHour, endHour, totalCost);
  const row = db.prepare('SELECT * FROM bookings WHERE id = ?').get(result.lastInsertRowid);
  db.close();
  return row;
}

function getBooking(bookingId) {
  const db = getDb();
  const row = db.prepare('SELECT * FROM bookings WHERE id = ?').get(bookingId);
  db.close();
  return row || null;
}

function cancelBooking(bookingId) {
  const db = getDb();
  db.prepare("UPDATE bookings SET status = 'cancelled' WHERE id = ?").run(bookingId);
  const row = db.prepare('SELECT * FROM bookings WHERE id = ?').get(bookingId);
  db.close();
  return row;
}

function isBookingCancelled(bookingId) {
  const db = getDb();
  const row = db.prepare('SELECT status FROM bookings WHERE id = ?').get(bookingId);
  db.close();
  return row && row.status === 'cancelled';
}

// ── Reports ───────────────────────────────────────────────────────────────────

function getRevenueByType() {
  const db = getDb();
  const rows = db.prepare(
    `SELECT s.type,
            COUNT(b.id) AS total_bookings,
            SUM(b.total_cost) AS total_revenue
     FROM bookings b
     JOIN spaces s ON s.id = b.space_id
     WHERE b.status = 'confirmed'
     GROUP BY s.type
     ORDER BY total_revenue DESC`
  ).all();
  db.close();
  return rows;
}

module.exports = {
  initDb,
  listMembers, getMember, createMember, deleteMember, memberHasBookings, getMemberBookings,
  listSpaces, getSpace, createSpace,
  isSlotConflict, createBooking, getBooking, cancelBooking, isBookingCancelled,
  getRevenueByType,
};
JSEOF

# ── Fix handlers.js ───────────────────────────────────────────────────────────
cat > /app/handlers.js << 'JSEOF'
'use strict';

const express = require('express');
const db = require('./database');
const calc = require('./calculator');
const { validateMember, validateSpace, validateBooking } = require('./models');

const router = express.Router();

// ── Members ──────────────────────────────────────────────────────────────────

router.post('/members', (req, res) => {
  const error = validateMember(req.body);
  if (error) return res.status(400).json({ error });
  const { name, email, membership_type, monthly_rate } = req.body;
  try {
    const member = db.createMember(name, email, membership_type, monthly_rate);
    return res.status(201).json(member);
  } catch (e) {
    if (e.message && e.message.includes('UNIQUE')) {
      return res.status(409).json({ error: 'Email already exists' });
    }
    throw e;
  }
});

router.get('/members', (req, res) => {
  const page = parseInt(req.query.page) || 1;
  const per_page = parseInt(req.query.per_page) || 20;
  const result = db.listMembers(page, per_page);
  return res.json({ ...result, page, per_page });
});

router.get('/members/:id', (req, res) => {
  const member = db.getMember(parseInt(req.params.id));
  if (!member) return res.status(404).json({ error: 'Member not found' });
  return res.json(member);
});

router.delete('/members/:id', (req, res) => {
  const memberId = parseInt(req.params.id);
  const member = db.getMember(memberId);
  if (!member) return res.status(404).json({ error: 'Member not found' });
  if (db.memberHasBookings(memberId)) {
    return res.status(409).json({ error: 'Member has bookings and cannot be deleted' });
  }
  db.deleteMember(memberId);
  return res.json({ deleted: true });
});

router.get('/members/:id/bookings', (req, res) => {
  const memberId = parseInt(req.params.id);
  const member = db.getMember(memberId);
  if (!member) return res.status(404).json({ error: 'Member not found' });
  const bookings = db.getMemberBookings(memberId);
  return res.json({ bookings });
});

// ── Spaces ────────────────────────────────────────────────────────────────────

router.post('/spaces', (req, res) => {
  const error = validateSpace(req.body);
  if (error) return res.status(400).json({ error });
  const { name, type, capacity, hourly_rate } = req.body;
  const space = db.createSpace(name, type, capacity, hourly_rate);
  return res.status(201).json(space);
});

router.get('/spaces', (req, res) => {
  const available = req.query.available;
  const spaces = db.listSpaces(available !== undefined ? available === 'true' : undefined);
  return res.json({ spaces });
});

router.get('/spaces/:id', (req, res) => {
  const space = db.getSpace(parseInt(req.params.id));
  if (!space) return res.status(404).json({ error: 'Space not found' });
  return res.json(space);
});

// ── Bookings ──────────────────────────────────────────────────────────────────

router.post('/bookings', (req, res) => {
  const error = validateBooking(req.body);
  if (error) return res.status(400).json({ error });
  const { member_id, space_id, booking_date, start_hour, end_hour } = req.body;

  const member = db.getMember(member_id);
  if (!member) return res.status(404).json({ error: 'Member not found' });
  const space = db.getSpace(space_id);
  if (!space) return res.status(404).json({ error: 'Space not found' });

  if (!space.available) {
    return res.status(409).json({ error: 'Space is not available for booking' });
  }

  if (db.isSlotConflict(space_id, booking_date, start_hour, end_hour)) {
    return res.status(409).json({ error: 'Time slot already booked' });
  }

  const booking = db.createBooking(member_id, space_id, booking_date, start_hour, end_hour);
  return res.status(201).json(booking);
});

router.get('/bookings/:id', (req, res) => {
  const booking = db.getBooking(parseInt(req.params.id));
  if (!booking) return res.status(404).json({ error: 'Booking not found' });
  return res.json(booking);
});

router.post('/bookings/:id/cancel', (req, res) => {
  const bookingId = parseInt(req.params.id);
  const booking = db.getBooking(bookingId);
  if (!booking) return res.status(404).json({ error: 'Booking not found' });
  if (db.isBookingCancelled(bookingId)) {
    return res.status(409).json({ error: 'Booking is already cancelled' });
  }
  const updated = db.cancelBooking(bookingId);
  return res.json(updated);
});

// ── Reports ───────────────────────────────────────────────────────────────────

router.get('/reports/revenue-by-type', (req, res) => {
  const data = db.getRevenueByType();
  return res.json({ revenue_by_type: data });
});

// ── Calculator endpoints ──────────────────────────────────────────────────────

router.post('/calculate/booking-cost', (req, res) => {
  const { space_id, start_hour, end_hour } = req.body;
  if (!space_id || start_hour === undefined || end_hour === undefined) {
    return res.status(400).json({ error: 'space_id, start_hour, and end_hour are required' });
  }
  const space = db.getSpace(parseInt(space_id));
  if (!space) return res.status(404).json({ error: 'Space not found' });

  const hours = calc.computeBookingHours(start_hour, end_hour);
  const cost = calc.computeBookingCost(space.hourly_rate, hours);
  return res.json({ hours, cost, space_id: parseInt(space_id) });
});

router.post('/calculate/loyalty-discount', (req, res) => {
  const { member_id, total } = req.body;
  if (!member_id || total === undefined) {
    return res.status(400).json({ error: 'member_id and total are required' });
  }
  const member = db.getMember(parseInt(member_id));
  if (!member) return res.status(404).json({ error: 'Member not found' });

  const bookings = db.getMemberBookings(parseInt(member_id));
  const discount = calc.computeLoyaltyDiscount(total, bookings.length);
  return res.json({
    total,
    discount,
    final_price: Math.round((total - discount) * 100) / 100,
  });
});

module.exports = { router };
JSEOF

# Restart server
cd /app
nohup node server.js > /app/server.log 2>&1 &
disown

echo "Waiting for API..."
for i in $(seq 1 30); do
  if (echo >/dev/tcp/localhost/3000) 2>/dev/null; then
    echo "API ready"
    break
  fi
  sleep 1
done
