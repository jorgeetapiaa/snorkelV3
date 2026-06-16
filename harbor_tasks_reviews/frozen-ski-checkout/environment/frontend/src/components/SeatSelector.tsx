import React, { useState } from 'react';

interface SeatSelectorProps {
  availableSeats: string[];
  maxSeats?: number;
  onSelectionChange: (selected: string[]) => void;
}

export function SeatSelector({ availableSeats, maxSeats = 8, onSelectionChange }: SeatSelectorProps) {
  const [selected, setSelected] = useState<Set<string>>(new Set());

  const toggle = (seatId: string) => {
    const next = new Set(selected);
    if (next.has(seatId)) {
      next.delete(seatId);
    } else if (next.size < maxSeats) {
      next.add(seatId);
    }
    setSelected(next);
    onSelectionChange([...next]);
  };

  return (
    <div data-testid="seat-selector" className="seat-selector">
      <p className="seat-count">{selected.size} of {maxSeats} seats selected</p>
      <div className="seat-grid">
        {availableSeats.map((seatId) => (
          <button
            key={seatId}
            data-testid={`seat-${seatId}`}
            className={`seat ${selected.has(seatId) ? 'selected' : 'available'}`}
            onClick={() => toggle(seatId)}
            aria-pressed={selected.has(seatId)}
          >
            {seatId}
          </button>
        ))}
      </div>
    </div>
  );
}
