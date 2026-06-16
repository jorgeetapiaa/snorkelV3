import type { SeatId } from '../ids/SeatId.js';

export interface CreateVenueDto {
  name: string;
  address: {
    street: string;
    city: string;
    state: string;
    zip: string;
  };
  sections: Array<{
    name: string;
    capacity: number;
    seatIds: SeatId[];
  }>;
  maxOccupancy: number;
}
