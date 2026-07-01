import type { Request, Response } from 'express';
import { BookingService } from '../../services/BookingService.js';
import type { CreateBookingDto, CancelBookingDto } from '../../types/dtos.js';

const service = new BookingService();

export async function createBooking(req: Request, res: Response): Promise<void> {
  const dto = req.body as CreateBookingDto;
  const result = await service.createBooking(dto);
  res.status(201).json({ data: result });
}

export async function cancelBooking(req: Request, res: Response): Promise<void> {
  const { bookingId } = req.params;
  const actorId = req.headers['x-actor-id'] as string ?? 'system';
  const result = await service.cancelBooking(bookingId, actorId);
  res.status(200).json({ data: result });
}

export async function getBookingStats(req: Request, res: Response): Promise<void> {
  const { eventId } = req.params;
  const stats = await service.getStats(eventId);
  res.status(200).json({ data: stats });
}
