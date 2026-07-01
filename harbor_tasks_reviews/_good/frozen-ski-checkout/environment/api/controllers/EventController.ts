import type { Request, Response } from 'express';
import { EventRepository } from '../../repositories/EventRepository.js';
import { VenueRepository } from '../../repositories/VenueRepository.js';

const eventRepo = new EventRepository();
const venueRepo = new VenueRepository();

export async function getEvent(req: Request, res: Response): Promise<void> {
  const event = await eventRepo.findById(req.params['id']!);
  res.status(200).json({ data: event });
}

export async function listUpcomingEvents(_req: Request, res: Response): Promise<void> {
  const events = await eventRepo.findUpcoming();
  res.status(200).json({ data: events });
}

export async function getVenue(req: Request, res: Response): Promise<void> {
  const venue = await venueRepo.findById(req.params['id']!);
  res.status(200).json({ data: venue });
}
