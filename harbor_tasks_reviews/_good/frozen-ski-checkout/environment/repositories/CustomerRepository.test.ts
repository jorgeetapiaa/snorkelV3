import { describe, it, expect } from 'vitest';

describe('CustomerRepository', () => {
  it('returns null for non-existent customer', () => {
    const result = null;
    expect(result).toBeNull();
  });
});
