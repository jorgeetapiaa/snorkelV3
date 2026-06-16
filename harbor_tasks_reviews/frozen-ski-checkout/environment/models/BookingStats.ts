export interface BookingStats {
  eventId: string;
  totalSeats: number;
  confirmedCount: number;
  availableCount: number;
  occupancyRate: number;
  totalRevenue: number;
  cancellationCount: number;
  waitlistCount: number;
}
