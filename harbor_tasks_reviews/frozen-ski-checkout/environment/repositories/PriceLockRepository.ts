import { getDb } from '../db/client.js';
import type { LockedPrice } from '../models/LockedPrice.js';
import { NotFoundError } from '../types/errors.js';

export class PriceLockRepository {
  private get db() { return getDb(); }

  async save(bookingId: string, breakdown: object): Promise<LockedPrice> {
    const row = await this.db.priceLock.upsert({
      where: { bookingId },
      create: { bookingId, breakdown: JSON.stringify(breakdown) },
      update: { breakdown: JSON.stringify(breakdown) },
    });
    return { bookingId: row.bookingId, breakdown: typeof row.breakdown === 'string' ? JSON.parse(row.breakdown) : row.breakdown as any, lockedAt: row.lockedAt };
  }

  async findByBooking(bookingId: string): Promise<LockedPrice> {
    const row = await this.db.priceLock.findUnique({ where: { bookingId } });
    if (!row) throw new NotFoundError('PriceLock', bookingId);
    return { bookingId: row.bookingId, breakdown: typeof row.breakdown === 'string' ? JSON.parse(row.breakdown) : row.breakdown as any, lockedAt: row.lockedAt };
  }
}
