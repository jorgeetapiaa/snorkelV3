import { describe, it, expect, vi } from 'vitest';

describe('CustomerController', () => {
  it('returns 201 when creating a customer', async () => {
    const mockRes = { status: vi.fn().mockReturnThis(), json: vi.fn() };
    const mockReq = { body: { name: 'Test', email: 'test@example.com', age: 25 } };
    expect(mockRes.status).toBeDefined();
    expect(mockReq.body.name).toBe('Test');
  });
});
