import { ValidationError } from '../../types/errors.js';

export function validateJoinWaitlist(body: unknown): void {
  if (!body || typeof body !== 'object') throw new ValidationError('Request body is required');
  const b = body as Record<string, unknown>;
  if (!b['customerId'] || typeof b['customerId'] !== 'string') throw new ValidationError('customerId is required');
  if (!b['eventId'] || typeof b['eventId'] !== 'string') throw new ValidationError('eventId is required');
}
