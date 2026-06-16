import React, { useState } from 'react';
import { EventsPage } from './pages/Events.js';
import { BookingPage } from './pages/Booking.js';

type Page = 'events' | 'booking';

export function App() {
  const [page, setPage] = useState<Page>('events');
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const CUSTOMER_ID = 'C1';

  const handleSelectEvent = (id: string) => {
    setSelectedEventId(id);
    setPage('booking');
  };

  const handleBookingSuccess = (bookingId: string) => {
    alert(`Booking confirmed! ID: ${bookingId}`);
    setPage('events');
  };

  return (
    <div className="app">
      <nav>
        <button onClick={() => setPage('events')}>Events</button>
      </nav>
      {page === 'events' && <EventsPage onSelectEvent={handleSelectEvent} />}
      {page === 'booking' && selectedEventId && (
        <BookingPage
          eventId={selectedEventId}
          customerId={CUSTOMER_ID}
          availableSeats={['F1','F2','F3','F4','F5','F6','A1','A2','C1','C2']}
          onSuccess={handleBookingSuccess}
        />
      )}
    </div>
  );
}
