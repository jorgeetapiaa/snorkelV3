import { describe, it, expect, beforeEach } from 'vitest';
import { AvailabilityService } from '../services/AvailabilityService.js';
import type { Event } from '../models/Event.js';

function makeEvent(id = 'E1'): Event {
  return { id, venueId: 'V1', name: 'Test', status: 'scheduled', scheduledAt: new Date('2030-06-03T14:00:00Z'), restrictions: {}, createdAt: new Date(), updatedAt: new Date() } as any;
}

class MockClock {
  private _now = new Date('2024-01-01T12:00:00Z');
  now() { return this._now; }
  advance(seconds: number) { this._now = new Date(this._now.getTime() + seconds * 1000); }
}

describe('AvailabilityService', () => {
  it('expired hold does not block a seat', () => {
    const clock = new MockClock();
    const svc = new AvailabilityService(() => clock.now());
    const event = makeEvent();
    svc.registerEvent(event.id);
    svc.hold(event.id, ['S1'], 30);
    clock.advance(31);
    const available = svc.getAvailableSeats(event, ['S1', 'S2']);
    expect(available).toContain('S1');
  });

  it('active hold blocks a seat', () => {
    const clock = new MockClock();
    const svc = new AvailabilityService(() => clock.now());
    const event = makeEvent();
    svc.registerEvent(event.id);
    svc.hold(event.id, ['S1'], 300);
    const available = svc.getAvailableSeats(event, ['S1', 'S2']);
    expect(available).not.toContain('S1');
    expect(available).toContain('S2');
  });
});
