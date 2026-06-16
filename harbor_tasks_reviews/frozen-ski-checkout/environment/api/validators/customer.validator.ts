import { ValidationError } from '../../types/errors.js';
import { isValidEmail } from '../../utils/validation.js';

export function validateCreateCustomer(body: unknown): void {
  if (!body || typeof body !== 'object') throw new ValidationError('Request body is required');
  const b = body as Record<string, unknown>;
  if (!b['name'] || typeof b['name'] !== 'string') throw new ValidationError('name is required');
  if (!b['email'] || typeof b['email'] !== 'string') throw new ValidationError('email is required');
  if (!isValidEmail(b['email'] as string)) throw new ValidationError('email is invalid');
  if (typeof b['age'] !== 'number' || b['age'] < 0) throw new ValidationError('age must be a non-negative number');
}
