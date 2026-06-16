import type { BookingId } from '../ids/BookingId.js';

export interface RefundResponseDto {
  bookingId: BookingId;
  refundAmount: number;
  policyApplied: string;
  processedAt: string;
}
