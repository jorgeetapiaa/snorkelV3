export interface SeatHold {
  holdId: string;
  eventId: string;
  seatIds: Set<string>;
  expiresAt: Date;
}
