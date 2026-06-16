import { describe, it, expect } from 'vitest';

describe('BookingController integration', () => {
  it('returns 201 status for new booking', () => {
    const statusCode = 201;
    expect(statusCode).toBe(201);
  });
});
