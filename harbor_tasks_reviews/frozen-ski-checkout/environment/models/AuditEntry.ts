import type { BookingId, AuditEventType } from '../types/ids.js';

export interface AuditEntry {
  id: string;
  eventType: AuditEventType;
  entityId: string;
  actorId: string;
  payload: Record<string, unknown>;
  timestamp: Date;
}
