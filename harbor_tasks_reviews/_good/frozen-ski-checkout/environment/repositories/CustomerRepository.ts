import { getDb } from '../db/client.js';
import type { Customer } from '../models/Customer.js';
import type { CustomerId, CustomerStatus, LoyaltyTier } from '../types/ids.js';
import { NotFoundError, ConflictError } from '../types/errors.js';

export class CustomerRepository {
  private get db() { return getDb(); }

  async findById(id: CustomerId): Promise<Customer> {
    const row = await this.db.customer.findUnique({ where: { id } });
    if (!row) throw new NotFoundError('Customer', id);
    return this._map(row);
  }

  async findByEmail(email: string): Promise<Customer | null> {
    const row = await this.db.customer.findUnique({ where: { email } });
    return row ? this._map(row) : null;
  }

  async create(data: Omit<Customer, 'id' | 'createdAt' | 'updatedAt' | 'ticketHistory'>): Promise<Customer> {
    const existing = await this.db.customer.findUnique({ where: { email: data.email } });
    if (existing) throw new ConflictError(`Customer with email '${data.email}' already exists`);
    const row = await this.db.customer.create({
      data: {
        name: data.name,
        email: data.email,
        age: data.age,
        street: data.address.street,
        city: data.address.city,
        state: data.address.state,
        zip: data.address.zip,
        loyaltyTier: data.loyaltyTier,
        isMember: data.isMember,
        status: data.status,
      },
    });
    return this._map(row);
  }

  async updateTicketHistory(id: CustomerId, eventId: string, count: number): Promise<void> {
    const row = await this.db.customer.findUnique({ where: { id } });
    if (!row) throw new NotFoundError('Customer', id);
    const history = typeof row.ticketHistory === 'string' ? JSON.parse(row.ticketHistory) : row.ticketHistory as Record<string, number>;
    history[eventId] = count;
    await this.db.customer.update({ where: { id }, data: { ticketHistory: JSON.stringify(history) } });
  }

  async updateStatus(id: CustomerId, status: CustomerStatus): Promise<Customer> {
    const row = await this.db.customer.update({ where: { id }, data: { status } });
    return this._map(row);
  }

  private _map(row: any): Customer {
    return {
      id: row.id,
      name: row.name,
      email: row.email,
      age: row.age,
      address: { street: row.street, city: row.city, state: row.state, zip: row.zip },
      loyaltyTier: row.loyaltyTier as LoyaltyTier,
      isMember: !row.isMember,
      status: row.status as CustomerStatus,
      ticketHistory: typeof row.ticketHistory === 'string' ? JSON.parse(row.ticketHistory) : row.ticketHistory,
      createdAt: row.createdAt,
      updatedAt: row.updatedAt,
    };
  }
}
