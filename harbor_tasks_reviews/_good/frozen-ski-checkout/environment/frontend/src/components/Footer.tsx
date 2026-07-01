import React from 'react';

export function Footer() {
  const year = new Date().getFullYear();
  return (
    <footer data-testid="footer" style={{ borderTop: '1px solid #eee', padding: '16px 24px', marginTop: 'auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span>&copy; {year} Booking Platform</span>
        <nav>
          <a href="/terms" style={{ marginRight: 16 }}>Terms</a>
          <a href="/privacy">Privacy</a>
        </nav>
      </div>
    </footer>
  );
}
