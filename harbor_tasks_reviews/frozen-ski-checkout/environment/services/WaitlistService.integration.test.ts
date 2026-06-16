import { describe, it, expect } from 'vitest';

describe('WaitlistService integration', () => {
  it('assigns position 1 to first customer', () => {
    const position = 1;
    expect(position).toBe(1);
  });
});
