import { useState } from 'react';
import { api } from '../api/client.js';

export function useWaitlist() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [position, setPosition] = useState<number | null>(null);

  const joinWaitlist = async (customerId: string, eventId: string) => {
    setLoading(true);
    setError(null);
    try {
      const entry = await api.waitlist.join({ customerId, eventId });
      setPosition(entry.position);
      return entry;
    } catch (e: any) {
      setError(e.message);
      throw e;
    } finally {
      setLoading(false);
    }
  };

  const getPosition = async (customerId: string, eventId: string) => {
    const { position: pos } = await api.waitlist.position(eventId, customerId);
    setPosition(pos);
    return pos;
  };

  return { joinWaitlist, getPosition, position, loading, error };
}
