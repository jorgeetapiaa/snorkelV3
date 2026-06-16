import React, { useState } from 'react';

interface DatePickerProps { value: string; onChange: (date: string) => void; min?: string; max?: string }

export function DatePicker({ value, onChange, min, max }: DatePickerProps) {
  return (
    <div data-testid="date-picker" style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
      <label htmlFor="date-input">Date</label>
      <input id="date-input" type="date" value={value} onChange={(e) => onChange(e.target.value)} min={min} max={max}
        style={{ padding: '8px 12px', border: '1px solid #ccc', borderRadius: 4 }} />
    </div>
  );
}
