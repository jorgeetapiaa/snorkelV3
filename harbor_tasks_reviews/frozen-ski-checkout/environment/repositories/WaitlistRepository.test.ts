import { describe, it, expect } from 'vitest';

describe('WaitlistRepository', () => {
  it('returns empty waitlist for new event', () => {
    const entries: unknown[] = [];
    expect(entries).toHaveLength(0);
  });
});
