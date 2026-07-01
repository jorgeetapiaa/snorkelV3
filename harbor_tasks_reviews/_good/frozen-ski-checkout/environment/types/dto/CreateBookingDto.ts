import type { CustomerId } from '../ids/CustomerId.js';
import type { EventId } from '../ids/EventId.js';
import type { SeatId } from '../ids/SeatId.js';

export interface CreateBookingDto {
  customerId: CustomerId;
  eventId: EventId;
  seatIds: SeatId[];
  hasCancellationCoverage?: boolean;
}
