import type { Request, Response, NextFunction } from 'express';
import { randomBytes } from 'crypto';

export function requestIdMiddleware(req: Request, res: Response, next: NextFunction): void {
  const existing = req.headers['x-request-id'];
  const requestId = typeof existing === 'string' ? existing : randomBytes(8).toString('hex');
  (req as Record<string, unknown>)['requestId'] = requestId;
  res.setHeader('X-Request-Id', requestId);
  next();
}
