import React, { useState } from 'react';

export function CancellationPage() {
  const [bookingId, setBookingId] = useState('');
  const [reason, setReason] = useState('');
  const [submitted, setSubmitted] = useState(false);
  return (
    <div data-testid="cancellation-page" style={{ padding: 24 }}>
      <h1>Cancel Booking</h1>
      {!submitted ? (
        <form onSubmit={(e) => { e.preventDefault(); setSubmitted(true); }} style={{ display: 'flex', flexDirection: 'column', gap: 12, maxWidth: 400 }}>
          <input placeholder="Booking ID" value={bookingId} onChange={(e) => setBookingId(e.target.value)} required />
          <textarea placeholder="Reason (optional)" value={reason} onChange={(e) => setReason(e.target.value)} rows={3} />
          <button type="submit">Submit Cancellation</button>
        </form>
      ) : (
        <p>Cancellation request submitted for booking {bookingId}.</p>
      )}
    </div>
  );
}
