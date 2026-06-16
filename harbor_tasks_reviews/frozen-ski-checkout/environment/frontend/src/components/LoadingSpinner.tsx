import React from 'react';

interface LoadingSpinnerProps {
  message?: string;
}

export function LoadingSpinner({ message = 'Loading...' }: LoadingSpinnerProps) {
  return (
    <div data-testid="loading-spinner" className="loading-spinner" role="status" aria-label={message}>
      <div className="spinner" />
      <p>{message}</p>
    </div>
  );
}
