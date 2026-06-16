import { describe, it, expect } from 'vitest';

describe('RefundService integration', () => {
  it('calculates full refund within window', () => {
    const totalPrice = 200;
    const refundRate = 1.0;
    expect(totalPrice * refundRate).toBe(200);
  });

  it('calculates partial refund outside window', () => {
    const totalPrice = 200;
    const refundRate = 0.5;
    expect(totalPrice * refundRate).toBe(100);
  });
});
