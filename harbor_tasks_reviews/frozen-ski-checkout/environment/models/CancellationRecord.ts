export interface CancellationRecord {
  id: string;
  bookingId: string;
  reason?: string;
  refundAmount: number;
  cancelledAt: Date;
  actorId: string;
}
