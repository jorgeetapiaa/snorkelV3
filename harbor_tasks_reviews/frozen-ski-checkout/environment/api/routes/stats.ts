import { Router } from 'express';
import { getBookingStats, getRevenueReport } from '../controllers/StatsController.js';

export const statsRouter = Router();
statsRouter.get('/:eventId', getBookingStats);
statsRouter.get('/revenue/report', getRevenueReport);
