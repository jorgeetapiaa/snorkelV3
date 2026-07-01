import { WaitlistRepository } from '../repositories/WaitlistRepository.js';
import type { WaitlistEntry } from '../models/WaitlistEntry.js';
import type { CustomerId, EventId, LoyaltyTier } from '../types/ids.js';

export class WaitlistService {
  private repo = new WaitlistRepository();
  async join(customerId: CustomerId, eventId: EventId, tier: LoyaltyTier): Promise<WaitlistEntry> {
    return this.repo.add(customerId, eventId, tier);
  }
  async getPosition(customerId: CustomerId, eventId: EventId): Promise<number> {
    return this.repo.findPosition(customerId, eventId);
  }
}
