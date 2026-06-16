import type { LoyaltyTier } from '../ids/LoyaltyTier.js';

export interface CreateCustomerDto {
  name: string;
  email: string;
  age: number;
  loyaltyTier?: LoyaltyTier;
}
