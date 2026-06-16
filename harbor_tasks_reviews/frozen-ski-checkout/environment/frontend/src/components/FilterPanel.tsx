import React from 'react';

interface FilterPanelProps { filters: Record<string, string>; onChange: (key: string, value: string) => void; onClear: () => void }

export function FilterPanel({ filters, onChange, onClear }: FilterPanelProps) {
  return (
    <div data-testid="filter-panel" style={{ display: 'flex', flexDirection: 'column', gap: 8, padding: 12, background: '#f5f5f5', borderRadius: 8 }}>
      {Object.entries(filters).map(([key, value]) => (
        <div key={key} style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <label style={{ minWidth: 80 }}>{key}</label>
          <input value={value} onChange={(e) => onChange(key, e.target.value)} style={{ flex: 1, padding: '4px 8px' }} />
        </div>
      ))}
      <button onClick={onClear} style={{ alignSelf: 'flex-end' }}>Clear All</button>
    </div>
  );
}
