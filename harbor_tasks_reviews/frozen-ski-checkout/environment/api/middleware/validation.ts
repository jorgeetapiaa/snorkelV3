import type { Request, Response, NextFunction } from 'express';
import { ValidationError } from '../../types/errors.js';

export function validateBody(schema: { parse: (data: unknown) => unknown }) {
  return (req: Request, _res: Response, next: NextFunction): void => {
    try {
      req.body = schema.parse(req.body);
      next();
    } catch (e: any) {
      next(new ValidationError(e.message ?? 'Invalid request body'));
    }
  };
}

export function validatePagination(req: Request, _res: Response, next: NextFunction): void {
  const page = parseInt(req.query['page'] as string ?? '1', 10);
  const pageSize = parseInt(req.query['pageSize'] as string ?? '20', 10);
  if (isNaN(page) || page < 1) return next(new ValidationError('page must be a positive integer'));
  if (isNaN(pageSize) || pageSize < 1 || pageSize > 100) return next(new ValidationError('pageSize must be between 1 and 100'));
  req.query['page'] = String(page);
  req.query['pageSize'] = String(pageSize);
  next();
}
