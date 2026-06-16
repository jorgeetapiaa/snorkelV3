import { useState } from 'react';
import { api } from '../api/client.js';

export function useBooking() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);

  const createBooking = async (customerId: string, eventId: string, seatIds: string[]) => {
    setLoading(true);
    setError(null);
    try {
      const booking = await api.bookings.create({ customerId, eventId, seatIds });
      setResult(booking);
      return booking;
    } catch (e: any) {
      setError(e.message);
      throw e;
    } finally {
      setLoading(false);
    }
  };

  const cancelBooking = async (bookingId: string) => {
    setLoading(true);
    setError(null);
    try {
      const refund = await api.bookings.cancel(bookingId);
      setResult(refund);
      return refund;
    } catch (e: any) {
      setError(e.message);
      throw e;
    } finally {
      setLoading(false);
    }
  };

  return { createBooking, cancelBooking, loading, error, result };
}
