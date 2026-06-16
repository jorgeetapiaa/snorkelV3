import type { RefundPolicy } from '../types/ids.js';

export interface RefundCalculation {
  bookingId: string;
  refundAmount: number;
  policyApplied: RefundPolicy;
  nonRefundableAmount: number;
  processedAt: Date;
}
