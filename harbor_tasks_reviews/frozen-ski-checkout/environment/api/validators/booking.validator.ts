import { ValidationError } from '../../types/errors.js';

export function validateCreateBooking(body: unknown): void {
  if (!body || typeof body !== 'object') throw new ValidationError('Request body is required');
  const b = body as Record<string, unknown>;
  if (!b['customerId'] || typeof b['customerId'] !== 'string') throw new ValidationError('customerId is required');
  if (!b['eventId'] || typeof b['eventId'] !== 'string') throw new ValidationError('eventId is required');
  if (!Array.isArray(b['seatIds']) || b['seatIds'].length === 0) throw new ValidationError('seatIds must be a non-empty array');
  if (b['seatIds'].some((s: unknown) => typeof s !== 'string')) throw new ValidationError('seatIds must be strings');
}

export function validateCancelBooking(params: Record<string, string>): void {
  if (!params['bookingId']) throw new ValidationError('bookingId is required');
}
