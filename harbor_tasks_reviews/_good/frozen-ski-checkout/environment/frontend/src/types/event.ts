export interface EventView {
  id: string;
  name: string;
  venueId: string;
  scheduledAt: string;
  status: 'scheduled' | 'cancelled' | 'completed';
  availableSeats: number;
  totalSeats: number;
}
