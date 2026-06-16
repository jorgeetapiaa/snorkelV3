export interface SeatAvailability {
  seatId: string;
  eventId: string;
  section: 'vip' | 'premium' | 'regular';
  available: boolean;
  heldUntil: Date | null;
  bookedBy: string | null;
}
