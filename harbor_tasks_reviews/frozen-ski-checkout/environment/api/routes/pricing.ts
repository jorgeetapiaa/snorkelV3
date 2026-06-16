import { Router } from 'express';
import { calculatePrice, getPriceBreakdown } from '../controllers/PricingController.js';

export const pricingRouter = Router();
pricingRouter.post('/calculate', calculatePrice);
pricingRouter.get('/breakdown/:bookingId', getPriceBreakdown);
