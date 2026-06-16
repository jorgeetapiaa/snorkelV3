import { Router } from 'express';
import { joinWaitlist, getWaitlist, getPosition } from '../controllers/WaitlistController.js';
import { asyncHandler } from '../../app.js';

export const waitlistRouter = Router();

waitlistRouter.post('/', asyncHandler(joinWaitlist));
waitlistRouter.get('/:eventId', asyncHandler(getWaitlist));
waitlistRouter.get('/:eventId/:customerId/position', asyncHandler(getPosition));
