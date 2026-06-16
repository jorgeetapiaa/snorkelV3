import { EventRepository } from '../repositories/EventRepository.js';
import type { Event } from '../models/Event.js';
import type { EventId } from '../types/ids.js';

export class EventService {
  private repo = new EventRepository();
  async getEvent(id: EventId): Promise<Event> { return this.repo.findById(id); }
  async listUpcoming(): Promise<Event[]> { return this.repo.findUpcoming(); }
}
