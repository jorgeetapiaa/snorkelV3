import type { CustomerId, EventId, LoyaltyTier } from '../types/ids.js';

export interface WaitlistEntry {
  id: string;
  customerId: CustomerId;
  eventId: EventId;
  loyaltyTier: LoyaltyTier;
  position: number;
  joinedAt: Date;
}
