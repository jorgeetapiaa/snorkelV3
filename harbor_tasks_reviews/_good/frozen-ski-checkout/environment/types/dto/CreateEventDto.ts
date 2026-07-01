import type { VenueId } from '../ids/VenueId.js';

export interface CreateEventDto {
  venueId: VenueId;
  name: string;
  scheduledAt: string;
  restrictions?: Record<string, unknown>;
}
