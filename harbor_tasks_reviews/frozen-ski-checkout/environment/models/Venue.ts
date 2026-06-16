import type { VenueId, SeatId, SeatSection } from '../types/ids.js';

export interface SeatRow {
  id: SeatId;
  section: SeatSection;
  row: string;
  number: number;
  isBlocked: boolean;
}

export interface VenueSection {
  name: string;
  capacity: number;
  seatIds: SeatId[];
}

export interface VenueAddress {
  street: string;
  city: string;
  state: string;
  zip: string;
}

export interface Venue {
  id: VenueId;
  name: string;
  address: VenueAddress;
  sections: VenueSection[];
  maxOccupancy: number;
  createdAt: Date;
  updatedAt: Date;
}
