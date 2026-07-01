import { z } from 'zod';

export const BookingRequestSchema = z.object({
  customerId: z.string().min(1),
  eventId: z.string().min(1),
  seatIds: z.array(z.string().min(1)).min(1).max(8),
  hasCancellationCoverage: z.boolean().nullable().optional(),
  notes: z.string().nullable().optional(),
});

export type BookingRequest = z.infer<typeof BookingRequestSchema>;

export const CancelBookingSchema = z.object({
  reason: z.string().nullable().optional(),
});

export type CancelBookingRequest = z.infer<typeof CancelBookingSchema>;
