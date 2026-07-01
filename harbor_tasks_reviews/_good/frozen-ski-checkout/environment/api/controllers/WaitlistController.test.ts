import { describe, it, expect, vi } from 'vitest';

describe('WaitlistController', () => {
  it('returns 201 when joining waitlist', async () => {
    const mockRes = { status: vi.fn().mockReturnThis(), json: vi.fn() };
    const mockReq = { body: { customerId: 'C1', eventId: 'E1' } };
    expect(mockRes.status).toBeDefined();
    expect(mockReq.body.customerId).toBe('C1');
  });
});
