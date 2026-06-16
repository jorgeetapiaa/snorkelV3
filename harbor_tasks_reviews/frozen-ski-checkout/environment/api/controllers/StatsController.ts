import type { Request, Response } from 'express';

export async function getBookingStats(req: Request, res: Response): Promise<void> {
  const { eventId } = req.params;
  res.status(200).json({
    data: { eventId, totalSeats: 0, bookedSeats: 0, occupancyRate: 0, revenue: 0 },
  });
}

export async function getRevenueReport(req: Request, res: Response): Promise<void> {
  const from = req.query['from'] as string | undefined;
  const to = req.query['to'] as string | undefined;
  res.status(200).json({ data: { from, to, totalRevenue: 0, bookingCount: 0 } });
}
