import React from 'react';

interface ConfirmationPageProps {
  bookingId: string;
  eventName: string;
  seatIds: string[];
  totalPrice: number;
  onBack: () => void;
}

export function ConfirmationPage({ bookingId, eventName, seatIds, totalPrice, onBack }: ConfirmationPageProps) {
  return (
    <div data-testid="confirmation-page" className="confirmation-page">
      <div className="confirmation-icon">✓</div>
      <h2>Booking Confirmed!</h2>
      <p data-testid="booking-id">Booking ID: <strong>{bookingId}</strong></p>
      <p data-testid="event-name">{eventName}</p>
      <p data-testid="seat-list">Seats: {seatIds.join(', ')}</p>
      <p data-testid="total-price">Total: ${totalPrice.toFixed(2)}</p>
      <button onClick={onBack}>Back to Events</button>
    </div>
  );
}
