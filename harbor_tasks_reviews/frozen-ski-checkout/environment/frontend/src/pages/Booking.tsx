import React, { useState } from 'react';
import { SeatSelector } from '../components/SeatSelector.js';
import { PriceSummary } from '../components/PriceSummary.js';
import { useBooking } from '../hooks/useBooking.js';

interface BookingPageProps {
  eventId: string;
  customerId: string;
  availableSeats: string[];
  onSuccess: (bookingId: string) => void;
}

export function BookingPage({ eventId, customerId, availableSeats, onSuccess }: BookingPageProps) {
  const [selectedSeats, setSelectedSeats] = useState<string[]>([]);
  const { createBooking, loading, error } = useBooking();

  const handleSubmit = async () => {
    if (selectedSeats.length === 0) return;
    const booking = await createBooking(customerId, eventId, selectedSeats);
    onSuccess(booking.bookingId);
  };

  return (
    <div data-testid="booking-page" className="booking-page">
      <h2>Select Seats</h2>
      <SeatSelector availableSeats={availableSeats} onSelectionChange={setSelectedSeats} />
      {error && <p data-testid="booking-error" className="error">{error}</p>}
      <button
        data-testid="confirm-booking"
        onClick={handleSubmit}
        disabled={loading || selectedSeats.length === 0}
      >
        {loading ? 'Booking...' : `Book ${selectedSeats.length} seat(s)`}
      </button>
    </div>
  );
}
