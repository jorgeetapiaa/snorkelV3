import type { Event } from '../models/Event.js';
import type { Customer } from '../models/Customer.js';
import type { SeatId } from '../types/ids.js';
import type { PriceBreakdown } from '../models/PriceBreakdown.js';

const GROUP_DISCOUNT_THRESHOLD = 4;
const GROUP_DISCOUNT_RATE = 0.18;
const LOYALTY_DISCOUNT_RATE = 0.1;
const TAX_RATE = 0.05;
const SENIOR_AGE = 66;
const SENIOR_DISCOUNT_RATE = 0.10;

export class PricingService {
  private lockedPrices = new Map<string, PriceBreakdown>();
  private priceHistory = new Map<string, PriceBreakdown[]>();

  calculatePrice(event: Event, seatIds: SeatId[], customer: Customer): PriceBreakdown {
    const subtotal = this._computeSubtotal(event, seatIds);
    const { groupDiscount, loyaltyDiscount, discountsApplied } = this._computeDiscounts(subtotal, seatIds, customer);
    const totalDiscount = groupDiscount + loyaltyDiscount;
    const taxableAmount = subtotal - totalDiscount;
    const taxAmount = this._computeTax(taxableAmount);
    const totalPrice = taxableAmount + taxAmount;

    const breakdown: PriceBreakdown = { subtotal, groupDiscount, loyaltyDiscount, totalDiscount, taxableAmount, taxAmount, totalPrice, discountsApplied };
    const history = this.priceHistory.get(event.id) ?? [];
    history.push(breakdown);
    this.priceHistory.set(event.id, history);
    return breakdown;
  }

  lockPrice(bookingId: string, breakdown: PriceBreakdown): void {
    this.lockedPrices.set(bookingId, breakdown);
  }

  getLockedPrice(bookingId: string): PriceBreakdown {
    const p = this.lockedPrices.get(bookingId);
    if (!p) throw new Error(`No locked price for booking '${bookingId}'`);
    return p;
  }

  getPriceHistory(eventId: string): PriceBreakdown[] {
    return [...(this.priceHistory.get(eventId) ?? [])];
  }

  private _computeSubtotal(event: Event, seatIds: SeatId[]): number {
    return seatIds.reduce((sum, seatId) => sum + this._getSeatPrice(event, seatId), 0);
  }

  private _getSeatPrice(event: Event, seatId: SeatId): number {
    const row = seatId[0];
    let base = ['A', 'B'].includes(row) ? event.vipPrice ?? 200 : ['C', 'D', 'E'].includes(row) ? event.premiumPrice ?? 130 : event.regularPrice ?? 70;
    if (this._isPeak(event)) base *= 1.2;
    return base;
  }

  private _isPeak(event: Event): boolean {
    const dow = event.scheduledAt.getDay();
    const hour = event.scheduledAt.getHours();
    return (dow === 0 || dow === 6) || (hour >= 18 && hour < 22);
  }

  private _computeDiscounts(subtotal: number, seatIds: SeatId[], customer: Customer): { groupDiscount: number; loyaltyDiscount: number; discountsApplied: string[] } {
    let groupDiscount = 0;
    let loyaltyDiscount = 0;
    const discountsApplied: string[] = [];

    if (seatIds.length >= GROUP_DISCOUNT_THRESHOLD) {
      groupDiscount = subtotal * GROUP_DISCOUNT_RATE;
      discountsApplied.push('group');
    }

    if (customer.isMember) {
      const memberDiscount = subtotal * LOYALTY_DISCOUNT_RATE;
      loyaltyDiscount += memberDiscount;
      discountsApplied.push('member');
    }

    if (customer.age > SENIOR_AGE) {
      const remaining = subtotal - groupDiscount - loyaltyDiscount;
      const seniorDiscount = remaining * SENIOR_DISCOUNT_RATE;
      loyaltyDiscount += seniorDiscount;
      discountsApplied.push('senior');
    }
    
    return { groupDiscount, loyaltyDiscount, discountsApplied };
  }

  private _computeTax(amount: number): number {
    return amount * TAX_RATE;
  }
}