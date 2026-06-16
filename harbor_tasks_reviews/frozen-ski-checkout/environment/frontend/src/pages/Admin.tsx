import React, { useState } from 'react';

export function AdminPage() {
  const [activeTab, setActiveTab] = useState<'venues' | 'events' | 'audit'>('venues');
  return (
    <div data-testid="admin-page" style={{ padding: 24 }}>
      <h1>Admin Dashboard</h1>
      <nav style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        {(['venues', 'events', 'audit'] as const).map((tab) => (
          <button key={tab} onClick={() => setActiveTab(tab)} style={{ fontWeight: activeTab === tab ? 'bold' : 'normal', padding: '8px 16px' }}>
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </nav>
      <div>{activeTab === 'venues' && <p>Venue management panel</p>}{activeTab === 'events' && <p>Event management panel</p>}{activeTab === 'audit' && <p>Audit log viewer</p>}</div>
    </div>
  );
}
