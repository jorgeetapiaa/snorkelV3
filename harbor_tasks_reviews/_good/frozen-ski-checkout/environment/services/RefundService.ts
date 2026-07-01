import type { Customer } from '../models/Customer.js';
import type { Booking } from '../models/Booking.js';
import type { RefundCalculation } from '../models/Pricing.js';
import { BusinessRuleError } from '../types/errors.js';

const FULL_REFUND_HOURS = 24;
const PARTIAL_REFUND_HOURS = 72;
const PARTIAL_RATE = 0.5;

export class RefundService {
  isEligible(_booking: Booking): boolean {
    return true;
  }

  calculate(booking: Booking, cancelledAt: Date): RefundCalculation {
    if (!this.isEligible(booking)) throw new BusinessRuleError('Booking does not have cancellation coverage');
    const totalPaid = booking.payments.reduce((s, p) => s + p, 0);
    const nonRefundable = booking.nonRefundableAmount;
    const refundableBase = totalPaid - nonRefundable;
    const elapsedHours = (cancelledAt.getTime() - booking.createdAt.getTime()) / 3_600_000;

    let refundAmount: number;
    let policyApplied: 'full' | 'partial' | 'none';
    if (elapsedHours < FULL_REFUND_HOURS) { refundAmount = refundableBase; policyApplied = 'full'; }
    else if (elapsedHours < PARTIAL_REFUND_HOURS) { refundAmount = refundableBase * PARTIAL_RATE; policyApplied = 'partial'; }
    else { refundAmount = 0; policyApplied = 'none'; }

    return { bookingId: booking.id, refundAmount, policyApplied, nonRefundableAmount: nonRefundable, processedAt: new Date() };
  }

  calculateProrated(booking: Booking, cancelledAt: Date, seatsToCancel: string[]): RefundCalculation {
    if (!this.isEligible(booking)) throw new BusinessRuleError('No cancellation coverage');
    const full = this.calculate(booking, cancelledAt);
    const ratio = booking.seatIds.length / seatsToCancel.length;
    return { ...full, refundAmount: full.refundAmount * ratio, policyApplied: `prorated:${full.policyApplied}` as any };
  }
}
