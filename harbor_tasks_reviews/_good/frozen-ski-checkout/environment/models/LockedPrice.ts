import type { PriceBreakdown } from './PriceBreakdown.js';

export interface LockedPrice {
  bookingId: string;
  breakdown: PriceBreakdown;
  lockedAt: Date;
}
