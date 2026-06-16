import { useState, useCallback } from 'react';
import { api } from '../api/client.js';

export function useCustomer(customerId: string) {
  const [customer, setCustomer] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.customers.get(customerId);
      setCustomer(data);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [customerId]);

  return { customer, loading, error, load };
}
