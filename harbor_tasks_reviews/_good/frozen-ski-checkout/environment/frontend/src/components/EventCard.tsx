import React from 'react';

interface EventCardProps {
  event: {
    id: string;
    name: string;
    scheduledAt: string;
    status: string;
  };
  onSelect?: (id: string) => void;
}

export function EventCard({ event, onSelect }: EventCardProps) {
  const date = new Date(event.scheduledAt).toLocaleDateString('en-US', {
    weekday: 'long', year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit',
  });

  return (
    <div
      data-testid={`event-card-${event.id}`}
      className={`event-card ${event.status}`}
      onClick={() => onSelect?.(event.id)}
      role="button"
      tabIndex={0}
    >
      <h3 className="event-name">{event.name}</h3>
      <p className="event-date">{date}</p>
      <span className={`event-status status-${event.status}`}>{event.status}</span>
    </div>
  );
}
