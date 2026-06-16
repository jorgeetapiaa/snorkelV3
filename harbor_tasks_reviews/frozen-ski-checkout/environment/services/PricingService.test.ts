import { describe, it, expect, beforeEach } from 'vitest';
import { PricingService } from '../services/PricingService.js';
import type { Event } from '../models/Event.js';
import type { Customer } from '../models/Customer.js';

function makeEvent(overrides: Partial<Event> = {}): Event {
  return {
    id: 'E1', venueId: 'V1', name: 'Test', status: 'scheduled',
    scheduledAt: new Date('2030-06-03T14:00:00Z'),
    restrictions: {}, createdAt: new Date(), updatedAt: new Date(),
    vipPrice: 25, premiumPrice: 18, regularPrice: 12,
    ...overrides,
  } as any;
}

function makeCustomer(isMember = false): Customer {
  return { id: 'C1', name: 'Test', email: 't@t.com', age: 30, address: { street: '', city: '', state: '', zip: '' }, loyaltyTier: 'standard', isMember, status: 'active', ticketHistory: {}, createdAt: new Date(), updatedAt: new Date() };
}

describe('PricingService', () => {
  let service: PricingService;
  beforeEach(() => { service = new PricingService(); });

  it('applies tax on discounted total, not subtotal', () => {
    const event = makeEvent();
    const customer = makeCustomer(false);
    const breakdown = service.calculatePrice(event, ['F1', 'F2', 'F3'], customer);
    const subtotal = 12 * 3;
    const discount = subtotal * 0.15;
    const expectedTax = (subtotal - discount) * 0.08;
    expect(Math.abs(breakdown.taxAmount - expectedTax)).toBeLessThan(0.01);
  });

  it('group discount is percentage of subtotal', () => {
    const event = makeEvent();
    const customer = makeCustomer(false);
    const breakdown = service.calculatePrice(event, ['F1', 'F2', 'F3'], customer);
    const subtotal = 12 * 3;
    expect(Math.abs(breakdown.groupDiscount - subtotal * 0.15)).toBeLessThan(0.01);
  });

  it('loyalty and group discounts are independent from original subtotal', () => {
    const event = makeEvent();
    const customer = makeCustomer(true);
    const breakdown = service.calculatePrice(event, ['F1', 'F2', 'F3'], customer);
    const subtotal = 12 * 3;
    const expectedGroup = subtotal * 0.15;
    const expectedLoyalty = subtotal * 0.10;
    expect(Math.abs(breakdown.groupDiscount - expectedGroup)).toBeLessThan(0.01);
    expect(Math.abs(breakdown.loyaltyDiscount - expectedLoyalty)).toBeLessThan(0.01);
  });
});
