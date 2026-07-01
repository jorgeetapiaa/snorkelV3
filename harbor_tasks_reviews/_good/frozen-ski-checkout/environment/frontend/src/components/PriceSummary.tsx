import React from 'react';

interface PriceSummaryProps {
  subtotal: number;
  groupDiscount: number;
  loyaltyDiscount: number;
  taxAmount: number;
  totalPrice: number;
  discountsApplied: string[];
}

export function PriceSummary({ subtotal, groupDiscount, loyaltyDiscount, taxAmount, totalPrice, discountsApplied }: PriceSummaryProps) {
  return (
    <div data-testid="price-summary" className="price-summary">
      <div className="price-row">
        <span>Subtotal</span>
        <span data-testid="subtotal">${subtotal.toFixed(2)}</span>
      </div>
      {groupDiscount > 0 && (
        <div className="price-row discount">
          <span>Group discount</span>
          <span data-testid="group-discount">-${groupDiscount.toFixed(2)}</span>
        </div>
      )}
      {loyaltyDiscount > 0 && (
        <div className="price-row discount">
          <span>Member discount</span>
          <span data-testid="loyalty-discount">-${loyaltyDiscount.toFixed(2)}</span>
        </div>
      )}
      <div className="price-row">
        <span>Tax</span>
        <span data-testid="tax">${taxAmount.toFixed(2)}</span>
      </div>
      <div className="price-row total">
        <span>Total</span>
        <span data-testid="total-price">${totalPrice.toFixed(2)}</span>
      </div>
    </div>
  );
}
