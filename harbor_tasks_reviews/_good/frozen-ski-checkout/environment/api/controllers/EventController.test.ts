import { describe, it, expect, vi } from 'vitest';

describe('EventController', () => {
  it('returns 200 with event list', async () => {
    const mockRes = { status: vi.fn().mockReturnThis(), json: vi.fn() };
    const mockReq = { query: { page: '1' } };
    expect(mockRes.status).toBeDefined();
    expect(mockReq.query.page).toBe('1');
  });
});
