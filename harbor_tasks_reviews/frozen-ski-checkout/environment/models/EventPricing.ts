export interface EventPricing {
  eventId: string;
  sections: Record<string, { basePrice: number; peakMultiplier: number }>;
  groupDiscountThreshold: number;
  groupDiscountRate: number;
  loyaltyDiscountRate: number;
  taxRate: number;
}
