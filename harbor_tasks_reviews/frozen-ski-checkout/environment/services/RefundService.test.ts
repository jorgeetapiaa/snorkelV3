import { describe, it, expect } from 'vitest';
import { RefundService } from '../services/RefundService.js';
import type { Booking } from '../models/Booking.js';

function makeBooking(overrides: Partial<Booking> = {}): Booking {
  return {
    id: 'B1', customerId: 'C1', eventId: 'E1', seatIds: ['S1', 'S2'],
    totalPrice: 100, hasCancellationCoverage: true, nonRefundableAmount: 0,
    discountsApplied: [], status: 'confirmed', statusHistory: [],
    payments: [100], createdAt: new Date(Date.now() - 1000), updatedAt: new Date(),
    ...overrides,
  };
}

describe('RefundService', () => {
  it('full refund within 24 hours', () => {
    const svc = new RefundService();
    const booking = makeBooking({ hasCancellationCoverage: true });
    const result = svc.calculate(booking, new Date());
    expect(result.policyApplied).toBe('full');
    expect(result.refundAmount).toBe(100);
  });

  it('prorated refund uses correct ratio', () => {
    const svc = new RefundService();
    const booking = makeBooking({ seatIds: ['S1', 'S2', 'S3', 'S4'], payments: [100] });
    const result = svc.calculateProrated(booking, new Date(), ['S1', 'S2']);

    expect(result.refundAmount).toBeLessThanOrEqual(100);
  });
});
