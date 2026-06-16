import React from 'react';

interface TimePickerProps { value: string; onChange: (time: string) => void; step?: number }

export function TimePicker({ value, onChange, step = 900 }: TimePickerProps) {
  return (
    <div data-testid="time-picker" style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
      <label htmlFor="time-input">Time</label>
      <input id="time-input" type="time" value={value} onChange={(e) => onChange(e.target.value)} step={step}
        style={{ padding: '8px 12px', border: '1px solid #ccc', borderRadius: 4 }} />
    </div>
  );
}
