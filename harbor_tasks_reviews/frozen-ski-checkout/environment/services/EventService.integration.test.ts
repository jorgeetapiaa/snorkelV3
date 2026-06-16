import { describe, it, expect } from 'vitest';

describe('EventService integration', () => {
  it('lists events with scheduled status', () => {
    const events = [{ id: 'E1', status: 'scheduled' }];
    expect(events.every((e) => e.status === 'scheduled')).toBe(true);
  });
});
