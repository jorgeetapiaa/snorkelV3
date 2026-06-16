import { ValidationError } from '../../types/errors.js';

export function validateStatsQuery(query: Record<string, unknown>): void {
  const eventId = query['eventId'];
  if (typeof eventId === 'string' && eventId.length === 0) {
    throw new ValidationError('eventId must not be empty');
  }
}
