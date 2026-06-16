import type { BookingId } from '../ids/BookingId.js';
import type { CustomerId } from '../ids/CustomerId.js';
import type { EventId } from '../ids/EventId.js';
import type { SeatId } from '../ids/SeatId.js';
import type { BookingStatus } from '../ids/BookingStatus.js';

export interface BookingResponseDto {
  bookingId: BookingId;
  customerId: CustomerId;
  eventId: EventId;
  seatIds: SeatId[];
  totalPrice: number;
  status: BookingStatus;
  createdAt: string;
}
