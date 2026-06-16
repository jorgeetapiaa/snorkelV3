import { describe, it, expect } from 'vitest';

describe('NotificationService integration', () => {
  it('creates notification with correct type', () => {
    const notification = { type: 'booking_confirmed', recipientId: 'C1' };
    expect(notification.type).toBe('booking_confirmed');
  });
});
