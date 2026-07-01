import type { LoyaltyTier } from '../ids/LoyaltyTier.js';

export interface UpdateCustomerDto {
  name?: string;
  email?: string;
  loyaltyTier?: LoyaltyTier;
}
