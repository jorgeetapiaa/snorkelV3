import { getDb } from '../db/client.js';
import type { Booking, BookingStatusEntry } from '../models/Booking.js';
import type { BookingId, CustomerId, EventId, BookingStatus } from '../types/ids.js';
import { NotFoundError } from '../types/errors.js';
import type { PaginatedResult, PaginationParams } from '../types/api.js';

export class BookingRepository {
  private get db() { return getDb(); }

  async findById(id: BookingId): Promise<Booking> {
    const row = await this.db.booking.findUnique({ where: { id } });
    if (!row) throw new NotFoundError('Booking', id);
    return this._map(row);
  }

  async findByCustomer(customerId: CustomerId, params: PaginationParams): Promise<PaginatedResult<Booking>> {
    const { page, pageSize } = params;
    const [rows, totalCount] = await Promise.all([
      this.db.booking.findMany({
        where: { customerId },
        orderBy: { createdAt: 'desc' },
        skip: (page - 1) * pageSize,
        take: pageSize,
      }),
      this.db.booking.count({ where: { customerId } }),
    ]);
    const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));
    return { items: rows.map(this._map), page, pageSize, totalCount, totalPages, hasNext: page < totalPages, hasPrev: page > 1 };
  }

  async findByEvent(eventId: EventId, status?: BookingStatus): Promise<Booking[]> {
    const rows = await this.db.booking.findMany({
      where: { eventId, ...(status ? { status } : {}) },
    });
    return rows.map(this._map);
  }

  async create(data: Omit<Booking, 'id' | 'statusHistory' | 'payments' | 'createdAt' | 'updatedAt'>): Promise<Booking> {
    const row = await this.db.booking.create({
      data: {
        customerId: data.customerId,
        eventId: data.eventId,
        seatIds: JSON.stringify(data.seatIds),
        totalPrice: data.totalPrice,
        hasCancellationCoverage: data.hasCancellationCoverage,
        nonRefundableAmount: data.nonRefundableAmount,
        discountsApplied: JSON.stringify(data.discountsApplied),
        status: data.status,
      },
    });
    return this._map(row);
  }

  async updateStatus(id: BookingId, status: BookingStatus, entry: BookingStatusEntry): Promise<Booking> {
    const row = await this.db.booking.findUnique({ where: { id } });
    if (!row) throw new NotFoundError('Booking', id);
    const history = (typeof row.statusHistory === 'string' ? JSON.parse(row.statusHistory) : row.statusHistory) as BookingStatusEntry[];
    history.push(entry);
    const updated = await this.db.booking.update({
      where: { id },
      data: { status, statusHistory: JSON.stringify(history) },
    });
    return this._map(updated);
  }

  async recordPayment(id: BookingId, amount: number): Promise<void> {
    const row = await this.db.booking.findUnique({ where: { id } });
    if (!row) throw new NotFoundError('Booking', id);
    const payments = (typeof row.payments === 'string' ? JSON.parse(row.payments) : row.payments) as number[];
    payments.push(amount);
    await this.db.booking.update({ where: { id }, data: { payments: JSON.stringify(payments) } });
  }

  private _map(row: any): Booking {
    return {
      id: row.id,
      customerId: row.customerId,
      eventId: row.eventId,
      seatIds: typeof row.seatIds === 'string' ? JSON.parse(row.seatIds) : row.seatIds,
      totalPrice: row.totalPrice,
      hasCancellationCoverage: row.hasCancellationCoverage,
      nonRefundableAmount: row.nonRefundableAmount,
      discountsApplied: typeof row.discountsApplied === 'string' ? JSON.parse(row.discountsApplied) : row.discountsApplied,
      status: row.status as BookingStatus,
      statusHistory: typeof row.statusHistory === 'string' ? JSON.parse(row.statusHistory) : row.statusHistory,
      payments: typeof row.payments === 'string' ? JSON.parse(row.payments) : row.payments,
      createdAt: row.createdAt,
      updatedAt: row.updatedAt,
    };
  }
}
