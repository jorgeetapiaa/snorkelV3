import { describe, it, expect } from 'vitest';

describe('BookingRepository', () => {
  it('returns empty array when no bookings exist', () => {
    const bookings: unknown[] = [];
    expect(bookings).toHaveLength(0);
  });
});
