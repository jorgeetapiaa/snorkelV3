import React, { useState } from 'react';

export function ReportsPage() {
  const [dateRange, setDateRange] = useState({ from: '', to: '' });
  return (
    <div data-testid="reports-page" style={{ padding: 24 }}>
      <h1>Reports</h1>
      <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
        <input type="date" value={dateRange.from} onChange={(e) => setDateRange((r) => ({ ...r, from: e.target.value }))} />
        <input type="date" value={dateRange.to} onChange={(e) => setDateRange((r) => ({ ...r, to: e.target.value }))} />
        <button>Generate</button>
      </div>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr><th>Metric</th><th>Value</th></tr></thead>
        <tbody><tr><td>Total Revenue</td><td>$0.00</td></tr><tr><td>Bookings</td><td>0</td></tr><tr><td>Cancellations</td><td>0</td></tr></tbody>
      </table>
    </div>
  );
}
