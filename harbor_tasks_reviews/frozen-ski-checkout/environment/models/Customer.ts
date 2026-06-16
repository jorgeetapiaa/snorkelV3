import type { CustomerId, CustomerStatus, LoyaltyTier } from '../types/ids.js';

export interface CustomerAddress {
  street: string;
  city: string;
  state: string;
  zip: string;
}

export interface Customer {
  id: CustomerId;
  name: string;
  email: string;
  age: number;
  address: CustomerAddress;
  loyaltyTier: LoyaltyTier;
  isMember: boolean;
  status: CustomerStatus;
  ticketHistory: Record<string, number>;
  createdAt: Date;
  updatedAt: Date;
}
