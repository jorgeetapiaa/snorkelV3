import React from 'react';

interface SeatMapProps { sections: Array<{ name: string; seats: Array<{ id: string; available: boolean }> }>; onSelect: (seatId: string) => void; selected: Set<string> }

export function SeatMap({ sections, onSelect, selected }: SeatMapProps) {
  return (
    <div data-testid="seat-map">
      {sections.map((section) => (
        <div key={section.name} style={{ marginBottom: 16 }}>
          <h3>{section.name}</h3>
          <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
            {section.seats.map((seat) => (
              <button key={seat.id} disabled={!seat.available} onClick={() => onSelect(seat.id)}
                style={{ width: 32, height: 32, background: selected.has(seat.id) ? '#4caf50' : seat.available ? '#e0e0e0' : '#f44336' }}>
                {seat.id}
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
