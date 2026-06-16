import { getDb } from '../db/client.js';
import type { Venue } from '../models/Venue.js';
import type { VenueId } from '../types/ids.js';
import { NotFoundError } from '../types/errors.js';

export class VenueRepository {
  private get db() { return getDb(); }

  async findById(id: VenueId): Promise<Venue> {
    const row = await this.db.venue.findUnique({ where: { id } });
    if (!row) throw new NotFoundError('Venue', id);
    return this._map(row);
  }

  async findAll(): Promise<Venue[]> {
    const rows = await this.db.venue.findMany({ orderBy: { name: 'asc' } });
    return rows.map(this._map);
  }

  async create(data: Omit<Venue, 'id' | 'createdAt' | 'updatedAt'>): Promise<Venue> {
    const row = await this.db.venue.create({
      data: {
        name: data.name,
        street: data.address.street,
        city: data.address.city,
        state: data.address.state,
        zip: data.address.zip,
        maxOccupancy: data.maxOccupancy,
        sections: JSON.stringify(data.sections),
      },
    });
    return this._map(row);
  }

  private _map(row: any): Venue {
    return {
      id: row.id,
      name: row.name,
      address: { street: row.street, city: row.city, state: row.state, zip: row.zip },
      sections: typeof row.sections === 'string' ? JSON.parse(row.sections) : row.sections,
      maxOccupancy: row.maxOccupancy,
      createdAt: row.createdAt,
      updatedAt: row.updatedAt,
    };
  }
}
