'use strict';

const MEMBER_TYPES = ['hot-desk', 'dedicated', 'private-office'];
const SPACE_TYPES = ['hot-desk', 'dedicated', 'private-office', 'conference-room'];

function validateMember(body) {
  const { name, email, membership_type } = body;
  if (!name || !email) return 'name and email are required';
  if (membership_type && !MEMBER_TYPES.includes(membership_type)) {
    return `membership_type must be one of: ${MEMBER_TYPES.join(', ')}`;
  }
  return null;
}

function validateSpace(body) {
  const { name, type, hourly_rate } = body;
  if (!name || !type || hourly_rate === undefined) return 'name, type, and hourly_rate are required';
  if (!SPACE_TYPES.includes(type)) return `type must be one of: ${SPACE_TYPES.join(', ')}`;
  if (typeof hourly_rate !== 'number' || hourly_rate <= 0) return 'hourly_rate must be a positive number';
  return null;
}

function validateBooking(body) {
  const { member_id, space_id, booking_date, start_hour, end_hour } = body;
  if (!member_id || !space_id || !booking_date || start_hour === undefined || end_hour === undefined) {
    return 'member_id, space_id, booking_date, start_hour, and end_hour are required';
  }
  if (start_hour >= end_hour) return 'start_hour must be before end_hour';
  if (start_hour < 0 || end_hour > 24) return 'hours must be between 0 and 24';
  return null;
}

module.exports = { validateMember, validateSpace, validateBooking };
