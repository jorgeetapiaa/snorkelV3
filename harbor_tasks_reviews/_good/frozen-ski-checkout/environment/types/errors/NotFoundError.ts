import { AppError } from './AppError.js';

export class NotFoundError extends AppError {
  constructor(resource: string, id: string) {
    super(404, `${resource} '${id}' not found`, 'NOT_FOUND');
  }
}
