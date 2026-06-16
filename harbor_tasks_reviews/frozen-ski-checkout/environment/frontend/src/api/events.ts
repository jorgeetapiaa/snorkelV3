import { api } from './client.js';
import type { EventView } from '../types/event.js';

export async function fetchEvents(page = 1, pageSize = 20): Promise<{ data: EventView[]; totalCount: number }> {
  const res = await api.get(`/events?page=${page}&pageSize=${pageSize}`);
  return res.json();
}

export async function fetchEvent(id: string): Promise<EventView> {
  const res = await api.get(`/events/${id}`);
  return res.json();
}
