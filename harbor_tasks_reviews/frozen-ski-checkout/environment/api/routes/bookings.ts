import { Router } from 'express';
import { createBooking, cancelBooking, getBookingStats } from '../controllers/BookingController.js';
import { asyncHandler } from '../../app.js';
import { validateBody } from '../middleware/validation.js';
import { BookingRequestSchema } from '../validators/BookingRequestSchema.js';

export const bookingRouter = Router();

bookingRouter.post('/', validateBody(BookingRequestSchema), asyncHandler(createBooking));
bookingRouter.delete('/:bookingId', asyncHandler(cancelBooking));
bookingRouter.get('/stats/:eventId', asyncHandler(getBookingStats));
