import express from 'express';
import type { Request, Response, NextFunction, RequestHandler } from 'express';
import { join } from 'path';
import { bookingRouter } from './api/routes/bookings.js';
import { customerRouter } from './api/routes/customers.js';
import { eventRouter, venueRouter } from './api/routes/events.js';
import { waitlistRouter } from './api/routes/waitlist.js';
import { errorHandler } from './api/middleware/errorHandler.js';
import { rateLimiter } from './api/middleware/rateLimiter.js';

export function createApp() {
  const app = express();
  app.use(express.json());
  app.use(rateLimiter());

  app.get('/health', (_req, res) => res.json({ status: 'ok' }));

  app.use('/api/bookings', bookingRouter);
  app.use('/api/customers', customerRouter);
  app.use('/api/events', eventRouter);
  app.use('/api/venues', venueRouter);
  app.use('/api/waitlist', waitlistRouter);

  app.use(express.static(join(import.meta.dirname, 'frontend', 'dist')));
  app.get('/', (_req, res) => res.sendFile(join(import.meta.dirname, 'frontend', 'dist', 'index.html')));

  app.use(errorHandler);
  return app;
}

export function asyncHandler(fn: (req: Request, res: Response, next: NextFunction) => Promise<void>): RequestHandler {
  return (req, res, next) => fn(req, res, next).catch(next);
}
