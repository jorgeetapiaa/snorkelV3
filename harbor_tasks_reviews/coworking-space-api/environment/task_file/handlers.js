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
    return res.status(200).json(member);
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
  return res.status(200).json(space);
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

  if (db.isSlotConflict(space_id, booking_date, start_hour, end_hour)) {
    return res.status(409).json({ error: 'Time slot already booked' });
  }

  const booking = db.createBooking(member_id, space_id, booking_date, start_hour, end_hour);
  return res.status(200).json(booking);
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
  const cost = calc.computeBookingCost(space.capacity, hours);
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
