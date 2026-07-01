export interface SeatPosition {
  seatId: string;
  row: string;
  number: number;
  x: number;
  y: number;
}

export interface SeatMap {
  venueId: string;
  seats: SeatPosition[];
  width: number;
  height: number;
}
