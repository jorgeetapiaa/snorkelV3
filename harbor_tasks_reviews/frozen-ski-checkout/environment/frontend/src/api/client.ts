const BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: { message: res.statusText } }));
    throw new Error(err.error?.message ?? 'Request failed');
  }
  const json = await res.json();
  return json.data;
}

export const api = {
  events: {
    list: () => request<any[]>('/events'),
    get: (id: string) => request<any>(`/events/${id}`),
  },
  bookings: {
    create: (data: any) => request<any>('/bookings', { method: 'POST', body: JSON.stringify(data) }),
    cancel: (id: string) => request<any>(`/bookings/${id}`, { method: 'DELETE' }),
    stats: (eventId: string) => request<any>(`/bookings/stats/${eventId}`),
  },
  customers: {
    get: (id: string) => request<any>(`/customers/${id}`),
    create: (data: any) => request<any>('/customers', { method: 'POST', body: JSON.stringify(data) }),
  },
  waitlist: {
    join: (data: any) => request<any>('/waitlist', { method: 'POST', body: JSON.stringify(data) }),
    list: (eventId: string) => request<any[]>(`/waitlist/${eventId}`),
    position: (eventId: string, customerId: string) => request<{ position: number }>(`/waitlist/${eventId}/${customerId}/position`),
  },
};
