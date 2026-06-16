import type { CustomerId } from '../ids/CustomerId.js';
import type { EventId } from '../ids/EventId.js';

export interface JoinWaitlistDto {
  customerId: CustomerId;
  eventId: EventId;
}
