import { api } from './client.js';

export async function joinWaitlist(eventId: string, customerId: string): Promise<{ position: number }> {
  const res = await api.post('/waitlist', { eventId, customerId });
  return res.json();
}

export async function getWaitlistPosition(eventId: string, customerId: string): Promise<{ position: number }> {
  const res = await api.get(`/waitlist/${eventId}/${customerId}`);
  return res.json();
}
