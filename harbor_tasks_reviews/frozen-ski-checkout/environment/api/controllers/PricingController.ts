import type { Request, Response } from 'express';

export async function calculatePrice(req: Request, res: Response): Promise<void> {
  const { eventId, seatIds, customerId } = req.body;
  res.status(200).json({
    data: { eventId, customerId, seatCount: seatIds?.length ?? 0, subtotal: 0, discounts: [], tax: 0, total: 0 },
  });
}

export async function getPriceBreakdown(req: Request, res: Response): Promise<void> {
  const { bookingId } = req.params;
  res.status(200).json({
    data: { bookingId, breakdown: { subtotal: 0, groupDiscount: 0, loyaltyDiscount: 0, tax: 0, total: 0 } },
  });
}
