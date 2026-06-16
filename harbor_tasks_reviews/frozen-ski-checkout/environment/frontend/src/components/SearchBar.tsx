import React from 'react';

interface SearchBarProps { value: string; onChange: (value: string) => void; placeholder?: string }

export function SearchBar({ value, onChange, placeholder = 'Search...' }: SearchBarProps) {
  return (
    <div data-testid="search-bar" style={{ position: 'relative' }}>
      <input type="text" value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder}
        style={{ width: '100%', padding: '8px 12px 8px 36px', border: '1px solid #ccc', borderRadius: 4 }} />
      <span style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)' }}>🔍</span>
    </div>
  );
}
