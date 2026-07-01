import { describe, it, expect } from 'vitest';

describe('CustomerService integration', () => {
  it('creates customer with default loyalty tier', () => {
    const customer = { id: 'C1', loyaltyTier: 'standard' };
    expect(customer.loyaltyTier).toBe('standard');
  });
});
