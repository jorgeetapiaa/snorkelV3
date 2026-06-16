import React from 'react';

interface NavBarProps { currentPath: string; onNavigate: (path: string) => void }

const NAV_ITEMS = [
  { path: '/', label: 'Home' },
  { path: '/events', label: 'Events' },
  { path: '/bookings', label: 'Bookings' },
  { path: '/admin', label: 'Admin' },
];

export function NavBar({ currentPath, onNavigate }: NavBarProps) {
  return (
    <nav data-testid="navbar" style={{ display: 'flex', gap: 16, padding: '12px 24px', borderBottom: '1px solid #eee' }}>
      {NAV_ITEMS.map((item) => (
        <button key={item.path} onClick={() => onNavigate(item.path)} style={{ fontWeight: currentPath === item.path ? 'bold' : 'normal' }}>
          {item.label}
        </button>
      ))}
    </nav>
  );
}
