import React from 'react';

export function HomePage() {
  return (
    <div data-testid="home-page" style={{ padding: 24 }}>
      <h1>Welcome to the Booking Platform</h1>
      <p>Browse upcoming events and book your seats.</p>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginTop: 24 }}>
        <div style={{ padding: 16, background: '#e3f2fd', borderRadius: 8 }}>
          <h3>Upcoming Events</h3>
          <p>View all scheduled events and availability.</p>
        </div>
        <div style={{ padding: 16, background: '#e8f5e9', borderRadius: 8 }}>
          <h3>My Bookings</h3>
          <p>Manage your reservations and cancellations.</p>
        </div>
        <div style={{ padding: 16, background: '#fff3e0', borderRadius: 8 }}>
          <h3>Waitlist</h3>
          <p>Join the waitlist for sold-out events.</p>
        </div>
      </div>
    </div>
  );
}
