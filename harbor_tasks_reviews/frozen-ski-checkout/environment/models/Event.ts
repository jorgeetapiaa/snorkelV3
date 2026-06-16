import type { EventId, VenueId, EventStatus } from '../types/ids.js';

export interface Event {
  id: EventId;
  venueId: VenueId;
  name: string;
  scheduledAt: Date;
  status: EventStatus;
  restrictions: Record<string, unknown>;
  createdAt: Date;
  updatedAt: Date;
}

export interface EventPricing {
  eventId: EventId;
  vipPrice: number;
  premiumPrice: number;
  regularPrice: number;
  peakMultiplier: number;
}
