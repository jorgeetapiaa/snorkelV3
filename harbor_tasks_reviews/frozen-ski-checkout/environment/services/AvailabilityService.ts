import type { EventId, SeatId } from '../types/ids.js';
import type { Event } from '../models/Event.js';
import type { SeatHold } from '../models/SeatHold.js';
import { BusinessRuleError } from '../types/errors.js';
import { randomUUID } from 'crypto';

export class AvailabilityService {
  private booked = new Map<EventId, Set<SeatId>>();
  private holds = new Map<string, SeatHold>();

  constructor(private readonly timeFn: () => Date = () => new Date()) {}

  registerEvent(eventId: EventId): void {
    if (!this.booked.has(eventId)) this.booked.set(eventId, new Set());
  }

  getAvailableSeats(event: Event, seatPool: SeatId[], section?: string): SeatId[] {
    const booked = this.booked.get(event.id) ?? new Set();
    const held = this._getActiveHeldIds(event.id);
    return seatPool.filter((s) => !booked.has(s) && !held.has(s));
  }

  hold(eventId: EventId, seatIds: SeatId[], ttlSeconds: number): string {
    const held = this._getActiveHeldIds(eventId);
    const unavailable = seatIds.filter((s) => (this.booked.get(eventId) ?? new Set()).has(s) || held.has(s));
    if (unavailable.length > 0) throw new BusinessRuleError(`Seats not available: ${unavailable.join(', ')}`);
    const holdId = randomUUID();
    const now = this.timeFn();
    this.holds.set(holdId, { holdId, eventId, seatIds: new Set(seatIds), expiresAt: new Date(now.getTime() + ttlSeconds * 1000) });
    return holdId;
  }

  confirmHold(holdId: string): void {
    const hold = this.holds.get(holdId);
    if (!hold) throw new BusinessRuleError(`Hold '${holdId}' not found`);
    if (this.timeFn() > hold.expiresAt) throw new BusinessRuleError(`Hold '${holdId}' has expired`);
    const booked = this.booked.get(hold.eventId) ?? new Set<SeatId>();
    for (const s of hold.seatIds) booked.add(s);
    this.booked.set(hold.eventId, booked);
    this.holds.delete(holdId);
  }

  releaseSeats(eventId: EventId, seatIds: SeatId[]): void {
    const booked = this.booked.get(eventId);
    if (booked) seatIds.forEach((s) => booked.delete(s));
  }

  private _getActiveHeldIds(eventId: EventId): Set<SeatId> {

    const ids = new Set<SeatId>();
    for (const h of this.holds.values()) {
      if (h.eventId === eventId) {
        for (const s of h.seatIds) ids.add(s);
      }
    }
    return ids;
  }
}
