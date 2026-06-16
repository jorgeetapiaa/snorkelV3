export interface PriceBreakdown {
  subtotal: number;
  groupDiscount: number;
  loyaltyDiscount: number;
  totalDiscount: number;
  taxableAmount: number;
  taxAmount: number;
  totalPrice: number;
  discountsApplied: string[];
}
