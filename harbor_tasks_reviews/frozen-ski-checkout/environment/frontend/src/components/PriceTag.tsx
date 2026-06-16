import React from 'react';

interface PriceTagProps { amount: number; currency?: string; discounted?: boolean }

export function PriceTag({ amount, currency = 'USD', discounted = false }: PriceTagProps) {
  const formatted = new Intl.NumberFormat('en-US', { style: 'currency', currency }).format(amount);
  return (
    <span data-testid="price-tag" style={{ color: discounted ? '#e53935' : '#333', fontWeight: 600, textDecoration: discounted ? 'line-through' : 'none' }}>
      {formatted}
    </span>
  );
}
