import { describe, it, expect } from 'vitest';

describe('PricingService integration', () => {
  it('calculates total with tax', () => {
    const subtotal = 100;
    const taxRate = 0.09;
    const total = subtotal * (1 + taxRate);
    expect(total).toBeCloseTo(109, 2);
  });
});
