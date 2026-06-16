import React from 'react';

interface EventFilterProps { statuses: string[]; selectedStatus: string; onStatusChange: (status: string) => void; onDateRangeChange: (from: string, to: string) => void }

export function EventFilter({ statuses, selectedStatus, onStatusChange, onDateRangeChange }: EventFilterProps) {
  return (
    <div data-testid="event-filter" style={{ display: 'flex', gap: 12, alignItems: 'center', padding: '8px 0' }}>
      <select value={selectedStatus} onChange={(e) => onStatusChange(e.target.value)}>
        <option value="">All</option>
        {statuses.map((s) => <option key={s} value={s}>{s}</option>)}
      </select>
      <input type="date" onChange={(e) => onDateRangeChange(e.target.value, '')} placeholder="From" />
      <input type="date" onChange={(e) => onDateRangeChange('', e.target.value)} placeholder="To" />
    </div>
  );
}
