export interface BookingView {
  id: string;
  eventId: string;
  customerId: string;
  seatIds: string[];
  status: 'pending' | 'confirmed' | 'cancelled';
  totalPrice: number;
  createdAt: string;
  hasCancellationCoverage: boolean;
}
