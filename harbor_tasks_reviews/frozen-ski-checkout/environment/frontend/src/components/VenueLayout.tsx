import React from 'react';

interface VenueLayoutProps { name: string; sections: Array<{ name: string; capacity: number; occupancy: number }> }

export function VenueLayout({ name, sections }: VenueLayoutProps) {
  return (
    <div data-testid="venue-layout" style={{ border: '1px solid #ddd', borderRadius: 8, padding: 16 }}>
      <h3>{name}</h3>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: 8 }}>
        {sections.map((s) => (
          <div key={s.name} style={{ padding: 8, background: s.occupancy >= s.capacity ? '#ffebee' : '#e8f5e9', borderRadius: 4 }}>
            <strong>{s.name}</strong>
            <div>{s.occupancy}/{s.capacity}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
