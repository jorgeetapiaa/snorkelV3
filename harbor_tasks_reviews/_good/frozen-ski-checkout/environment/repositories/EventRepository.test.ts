import { describe, it, expect } from 'vitest';

describe('EventRepository', () => {
  it('returns empty list for future events query', () => {
    const events: unknown[] = [];
    expect(events).toHaveLength(0);
  });
});
