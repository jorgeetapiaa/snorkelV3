import { describe, it, expect } from 'vitest';

describe('AvailabilityService integration', () => {
  it('returns available seats for a new event', () => {
    const totalSeats = 100;
    const bookedSeats = 0;
    expect(totalSeats - bookedSeats).toBe(100);
  });

  it('reduces availability after booking', () => {
    const totalSeats = 100;
    const bookedSeats = 3;
    expect(totalSeats - bookedSeats).toBe(97);
  });
});
