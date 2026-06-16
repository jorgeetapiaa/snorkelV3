import { getDb } from '../db/client.js';
import type { AuditEntry } from '../models/AuditEntry.js';
import type { AuditEventType } from '../types/ids.js';
import { randomUUID } from 'crypto';

export class AuditRepository {
  private get db() { return getDb(); }

  async log(eventType: AuditEventType, entityId: string, actorId: string, payload: Record<string, unknown>): Promise<AuditEntry> {
    const row = await this.db.auditLog.create({
      data: { eventType, entityId, actorId, payload: JSON.stringify(payload) },
    });
    return this._map(row);
  }

  async findByEntity(entityId: string): Promise<AuditEntry[]> {
    const rows = await this.db.auditLog.findMany({
      where: { entityId },
      orderBy: { timestamp: 'desc' },
    });
    return rows.map(this._map);
  }

  async findByType(eventType: AuditEventType): Promise<AuditEntry[]> {
    const rows = await this.db.auditLog.findMany({
      where: { eventType },
      orderBy: { timestamp: 'desc' },
    });
    return rows.map(this._map);
  }

  private _map(row: any): AuditEntry {
    return {
      id: row.id,
      eventType: row.eventType as AuditEventType,
      entityId: row.entityId,
      actorId: row.actorId,
      payload: typeof row.payload === 'string' ? JSON.parse(row.payload) : row.payload,
      timestamp: row.timestamp,
    };
  }
}
