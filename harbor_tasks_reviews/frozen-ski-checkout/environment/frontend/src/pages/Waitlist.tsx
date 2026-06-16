import React, { useState } from 'react';

export function WaitlistPage() {
  const [eventId, setEventId] = useState('');
  const [joined, setJoined] = useState(false);
  return (
    <div data-testid="waitlist-page" style={{ padding: 24 }}>
      <h1>Waitlist</h1>
      {!joined ? (
        <div style={{ display: 'flex', gap: 8 }}>
          <input placeholder="Event ID" value={eventId} onChange={(e) => setEventId(e.target.value)} />
          <button onClick={() => setJoined(true)} disabled={!eventId}>Join Waitlist</button>
        </div>
      ) : (
        <div style={{ padding: 16, background: '#e8f5e9', borderRadius: 8 }}>
          <p>You are on the waitlist for event {eventId}. We will notify you when a spot opens.</p>
        </div>
      )}
    </div>
  );
}
