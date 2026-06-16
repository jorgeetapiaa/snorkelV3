import React from 'react';

interface BookingStatsProps {
  stats: {
    totalSeats: number;
    confirmedCount: number;
    availableCount: number;
    occupancyRate: number;
    totalRevenue: number;
    cancellationCount: number;
    waitlistCount: number;
  };
}

export function BookingStats({ stats }: BookingStatsProps) {
  const pct = (stats.occupancyRate * 100).toFixed(1);
  return (
    <div data-testid="booking-stats" className="booking-stats">
      <div className="stat">
        <span className="stat-label">Occupancy</span>
        <span data-testid="occupancy-rate" className="stat-value">{pct}%</span>
      </div>
      <div className="stat">
        <span className="stat-label">Available</span>
        <span data-testid="available-count" className="stat-value">{stats.availableCount}</span>
      </div>
      <div className="stat">
        <span className="stat-label">Revenue</span>
        <span data-testid="total-revenue" className="stat-value">${stats.totalRevenue.toFixed(2)}</span>
      </div>
      <div className="stat">
        <span className="stat-label">Waitlist</span>
        <span data-testid="waitlist-count" className="stat-value">{stats.waitlistCount}</span>
      </div>
    </div>
  );
}
