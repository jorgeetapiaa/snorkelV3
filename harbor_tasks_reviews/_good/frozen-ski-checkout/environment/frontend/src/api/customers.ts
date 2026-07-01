import { api } from './client.js';
import type { CustomerView } from '../types/customer.js';

export async function fetchCustomer(id: string): Promise<CustomerView> {
  const res = await api.get(`/customers/${id}`);
  return res.json();
}

export async function updateCustomer(id: string, data: Partial<CustomerView>): Promise<CustomerView> {
  const res = await api.put(`/customers/${id}`, data);
  return res.json();
}
