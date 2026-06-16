import { getDb } from '../db/client.js';
import type { WaitlistEntry } from '../models/WaitlistEntry.js';
import type { CustomerId, EventId, LoyaltyTier } from '../types/ids.js';
import { ConflictError, NotFoundError } from '../types/errors.js';

const TIER_RANK: Record<string, number> = { standard: 0, silver: 1, gold: 2, platinum: 3 };

export class WaitlistRepository {
  private get db() { return getDb(); }

  async findByEvent(eventId: EventId): Promise<WaitlistEntry[]> {
    const rows = await this.db.waitlistEntry.findMany({
      where: { eventId },
      orderBy: { position: 'asc' },
    });
    return rows.map(this._map);
  }

  async findPosition(customerId: CustomerId, eventId: EventId): Promise<number> {
    const row = await this.db.waitlistEntry.findUnique({
      where: { customerId_eventId: { customerId, eventId } },
    });
    if (!row) throw new NotFoundError('WaitlistEntry', `${customerId}:${eventId}`);
    return row.position;
  }

  async add(customerId: CustomerId, eventId: EventId, loyaltyTier: LoyaltyTier): Promise<WaitlistEntry> {
    const existing = await this.db.waitlistEntry.findUnique({
      where: { customerId_eventId: { customerId, eventId } },
    });
    if (existing) throw new ConflictError(`Customer '${customerId}' already on waitlist for event '${eventId}'`);

    const current = await this.db.waitlistEntry.findMany({ where: { eventId }, orderBy: { position: 'asc' } });

    const tierRank = TIER_RANK[loyaltyTier] ?? 0;
    let insertAt = current.length + 1;
    for (let i = 0; i < current.length; i++) {
      const entryRank = TIER_RANK[current[i].loyaltyTier] ?? 0;
      if (tierRank > entryRank) {
        insertAt = current[i].position;
        break;
      }
    }

    await this.db.waitlistEntry.updateMany({
      where: { eventId, position: { gte: insertAt } },
      data: { position: { increment: 1 } },
    });

    const row = await this.db.waitlistEntry.create({
      data: { customerId, eventId, loyaltyTier, position: insertAt },
    });
    return this._map(row);
  }

  async remove(customerId: CustomerId, eventId: EventId): Promise<void> {
    const row = await this.db.waitlistEntry.findUnique({
      where: { customerId_eventId: { customerId, eventId } },
    });
    if (!row) throw new NotFoundError('WaitlistEntry', `${customerId}:${eventId}`);
    await this.db.waitlistEntry.delete({ where: { customerId_eventId: { customerId, eventId } } });

    await this.db.waitlistEntry.updateMany({
      where: { eventId, position: { gt: row.position } },
      data: { position: { decrement: 1 } },
    });
  }

  async promoteNext(eventId: EventId): Promise<CustomerId | null> {
    const first = await this.db.waitlistEntry.findFirst({
      where: { eventId },
      orderBy: { position: 'asc' },
    });
    if (!first) return null;
    await this.remove(first.customerId, eventId);
    return first.customerId;
  }

  async count(eventId: EventId): Promise<number> {
    return this.db.waitlistEntry.count({ where: { eventId } });
  }

  private _map(row: any): WaitlistEntry {
    return {
      id: row.id,
      customerId: row.customerId,
      eventId: row.eventId,
      loyaltyTier: row.loyaltyTier as LoyaltyTier,
      position: row.position,
      joinedAt: row.joinedAt,
    };
  }
}
