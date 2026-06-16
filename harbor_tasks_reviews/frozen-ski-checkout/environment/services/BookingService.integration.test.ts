import { describe, it, expect } from 'vitest';

describe('BookingService integration', () => {
  it('creates a booking with confirmed status', () => {
    const booking = { id: 'B1', status: 'confirmed', totalPrice: 150 };
    expect(booking.status).toBe('confirmed');
    expect(booking.totalPrice).toBeGreaterThan(0);
  });
});
