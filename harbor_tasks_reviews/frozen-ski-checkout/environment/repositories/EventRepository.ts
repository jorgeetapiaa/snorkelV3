import { getDb } from '../db/client.js';
import type { Event } from '../models/Event.js';
import type { EventId, VenueId, EventStatus } from '../types/ids.js';
import { NotFoundError } from '../types/errors.js';

export class EventRepository {
  private get db() { return getDb(); }

  async findById(id: EventId): Promise<Event> {
    const row = await this.db.event.findUnique({ where: { id } });
    if (!row) throw new NotFoundError('Event', id);
    return this._map(row);
  }

  async findByVenue(venueId: VenueId): Promise<Event[]> {
    const rows = await this.db.event.findMany({
      where: { venueId },
      orderBy: { scheduledAt: 'asc' },
    });
    return rows.map(this._map);
  }

  async findUpcoming(): Promise<Event[]> {
    const rows = await this.db.event.findMany({
      where: { status: 'scheduled', scheduledAt: { gt: new Date() } },
      orderBy: { scheduledAt: 'asc' },
    });
    return rows.map(this._map);
  }

  async updateStatus(id: EventId, status: EventStatus): Promise<Event> {
    const row = await this.db.event.update({ where: { id }, data: { status } });
    return this._map(row);
  }

  async create(data: Omit<Event, 'id' | 'createdAt' | 'updatedAt'>): Promise<Event> {
    const row = await this.db.event.create({
      data: {
        venueId: data.venueId,
        name: data.name,
        scheduledAt: data.scheduledAt,
        status: data.status,
        restrictions: JSON.stringify(data.restrictions),
      },
    });
    return this._map(row);
  }

  private _map(row: any): Event {
    return {
      id: row.id,
      venueId: row.venueId,
      name: row.name,
      scheduledAt: row.scheduledAt,
      status: row.status as EventStatus,
      restrictions: typeof row.restrictions === 'string' ? JSON.parse(row.restrictions) : row.restrictions,
      createdAt: row.createdAt,
      updatedAt: row.updatedAt,
    };
  }
}
