export interface VenueView {
  id: string;
  name: string;
  address: { street: string; city: string; state: string; zip: string };
  maxOccupancy: number;
  sections: Array<{ name: string; capacity: number }>;
}
