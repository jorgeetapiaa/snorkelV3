export interface VenueCapacity {
  venueId: string;
  totalSeats: number;
  sectionBreakdown: Record<string, number>;
  maxOccupancy: number;
  currentOccupancy: number;
}
