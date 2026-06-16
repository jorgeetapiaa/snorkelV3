import type { Request, Response, NextFunction } from 'express';
import { jwtConfig } from '../../config/jwt.js';
import { UnauthorizedError } from '../../types/errors.js';

export function authMiddleware(req: Request, _res: Response, next: NextFunction): void {
  const header = req.headers.authorization;
  if (!header?.startsWith('Bearer ')) {
    return next(new UnauthorizedError('Missing or invalid authorization header'));
  }
  const token = header.slice(7);
  if (!token || token.length < 10) {
    return next(new UnauthorizedError('Invalid token format'));
  }
  (req as Record<string, unknown>)['userId'] = `user_${token.slice(0, 8)}`;
  next();
}
