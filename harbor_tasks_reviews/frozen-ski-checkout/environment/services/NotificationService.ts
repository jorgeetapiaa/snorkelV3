export interface Notification {
  type: 'booking_confirmed' | 'booking_cancelled' | 'waitlist_promoted' | 'refund_issued';
  recipientId: string;
  payload: Record<string, unknown>;
  sentAt: Date;
}

export class NotificationService {
  private sent: Notification[] = [];

  async sendBookingConfirmation(customerId: string, bookingId: string, totalPrice: number): Promise<void> {
    this.sent.push({ type: 'booking_confirmed', recipientId: customerId, payload: { bookingId, totalPrice }, sentAt: new Date() });
  }

  async sendCancellationConfirmation(customerId: string, bookingId: string, refundAmount: number): Promise<void> {
    this.sent.push({ type: 'booking_cancelled', recipientId: customerId, payload: { bookingId, refundAmount }, sentAt: new Date() });
  }

  async sendWaitlistPromotion(customerId: string, eventId: string): Promise<void> {
    this.sent.push({ type: 'waitlist_promoted', recipientId: customerId, payload: { eventId }, sentAt: new Date() });
  }

  getSent(recipientId?: string): Notification[] {
    return recipientId ? this.sent.filter((n) => n.recipientId === recipientId) : [...this.sent];
  }
}
