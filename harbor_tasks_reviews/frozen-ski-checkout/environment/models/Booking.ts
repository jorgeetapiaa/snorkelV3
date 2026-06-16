import type { BookingId, CustomerId, EventId, SeatId, BookingStatus } from '../types/ids.js';

export interface BookingStatusEntry {
  status: BookingStatus;
  transitionedAt: Date;
  actorId: string;
}

export interface Booking {
  id: BookingId;
  customerId: CustomerId;
  eventId: EventId;
  seatIds: SeatId[];
  totalPrice: number;
  hasCancellationCoverage: boolean;
  nonRefundableAmount: number;
  discountsApplied: string[];
  status: BookingStatus;
  statusHistory: BookingStatusEntry[];
  payments: number[];
  createdAt: Date;
  updatedAt: Date;
}
