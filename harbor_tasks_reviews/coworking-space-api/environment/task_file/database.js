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
  const offset = page * perPage;
  const db = getDb();
  const members = db.prepare(
    'SELECT * FROM members WHERE active = 1 ORDER BY id LIMIT ? OFFSET ?'
  ).all(perPage, offset);
  const total = db.prepare('SELECT COUNT(*) as count FROM members WHERE active = 1').get().count;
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
  const rows = db.prepare('SELECT * FROM bookings ORDER BY id').all();
  db.close();
  return rows;
}

// ── Spaces ────────────────────────────────────────────────────────────────────

function listSpaces(available) {
  const db = getDb();
  let rows;
  if (available !== undefined) {
    rows = db.prepare('SELECT * FROM spaces ORDER BY id').all();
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
  return row.count === 0;
}

function createBooking(memberId, spaceId, bookingDate, startHour, endHour) {
  const totalCost = 0;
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
            COUNT(b.id) AS total_revenue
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
