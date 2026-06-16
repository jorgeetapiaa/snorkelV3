import React from 'react';
import { useEvents } from '../hooks/useEvents.js';
import { EventCard } from '../components/EventCard.js';

interface EventsPageProps {
  onSelectEvent: (id: string) => void;
}

export function EventsPage({ onSelectEvent }: EventsPageProps) {
  const { events, loading, error } = useEvents();

  if (loading) return <div data-testid="loading">Loading events...</div>;
  if (error) return <div data-testid="error" className="error">{error}</div>;

  return (
    <div data-testid="events-page" className="events-page">
      <h1>Upcoming Events</h1>
      {events.length === 0 ? (
        <p data-testid="no-events">No upcoming events</p>
      ) : (
        <div className="events-grid">
          {events.map((event) => (
            <EventCard key={event.id} event={event} onSelect={onSelectEvent} />
          ))}
        </div>
      )}
    </div>
  );
}
