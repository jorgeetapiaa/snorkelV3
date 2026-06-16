import { ValidationError } from '../../types/errors.js';
import { isValidDate, isFutureDate } from '../../utils/validation.js';

export function validateCreateEvent(body: unknown): void {
  if (!body || typeof body !== 'object') throw new ValidationError('Request body is required');
  const b = body as Record<string, unknown>;
  if (!b['venueId'] || typeof b['venueId'] !== 'string') throw new ValidationError('venueId is required');
  if (!b['name'] || typeof b['name'] !== 'string') throw new ValidationError('name is required');
  if (!b['scheduledAt'] || typeof b['scheduledAt'] !== 'string') throw new ValidationError('scheduledAt is required');
  if (!isValidDate(b['scheduledAt'] as string)) throw new ValidationError('scheduledAt must be a valid ISO date');
  if (!isFutureDate(new Date(b['scheduledAt'] as string))) throw new ValidationError('scheduledAt must be in the future');
}
