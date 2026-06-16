import { ValidationError } from '../../types/errors.js';

export function validateVenueInput(body: Record<string, unknown>): void {
  if (!body['name'] || typeof body['name'] !== 'string') {
    throw new ValidationError('Venue name is required');
  }
  if (!body['maxOccupancy'] || typeof body['maxOccupancy'] !== 'number' || body['maxOccupancy'] <= 0) {
    throw new ValidationError('maxOccupancy must be a positive number');
  }
}
