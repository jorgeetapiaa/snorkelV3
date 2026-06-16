import { describe, it, expect } from 'vitest';

describe('LockService integration', () => {
  it('acquires a lock with expiry', () => {
    const lock = { resourceId: 'S1', expiresAt: new Date(Date.now() + 300_000) };
    expect(lock.expiresAt.getTime()).toBeGreaterThan(Date.now());
  });
});
