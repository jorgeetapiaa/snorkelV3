import React from 'react';

interface WaitlistBadgeProps {
  position: number | null;
  eventId: string;
  onJoin?: () => void;
}

export function WaitlistBadge({ position, eventId, onJoin }: WaitlistBadgeProps) {
  if (position === null) {
    return (
      <button
        data-testid={`join-waitlist-${eventId}`}
        className="waitlist-join-btn"
        onClick={onJoin}
      >
        Join Waitlist
      </button>
    );
  }

  return (
    <div data-testid={`waitlist-position-${eventId}`} className="waitlist-badge">
      <span>Waitlist position: </span>
      <strong data-testid="position-number">{position}</strong>
    </div>
  );
}
