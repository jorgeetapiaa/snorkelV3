import type { BookingId } from '../ids/BookingId.js';

export interface CancelBookingDto {
  bookingId: BookingId;
  reason?: string;
}
