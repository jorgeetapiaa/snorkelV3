import type { Request, Response } from 'express';
import { WaitlistRepository } from '../../repositories/WaitlistRepository.js';
import type { JoinWaitlistDto } from '../../types/dtos.js';
import type { LoyaltyTier } from '../../types/ids.js';
import { CustomerRepository } from '../../repositories/CustomerRepository.js';

const waitlistRepo = new WaitlistRepository();
const customerRepo = new CustomerRepository();

export async function joinWaitlist(req: Request, res: Response): Promise<void> {
  const dto = req.body as JoinWaitlistDto;
  const customer = await customerRepo.findById(dto.customerId);
  const entry = await waitlistRepo.add(dto.customerId, dto.eventId, customer.loyaltyTier as LoyaltyTier);
  res.status(201).json({ data: entry });
}

export async function getWaitlist(req: Request, res: Response): Promise<void> {
  const entries = await waitlistRepo.findByEvent(req.params['eventId']!);
  res.status(200).json({ data: entries });
}

export async function getPosition(req: Request, res: Response): Promise<void> {
  const { customerId, eventId } = req.params;
  const position = await waitlistRepo.findPosition(customerId!, eventId!);
  res.status(200).json({ data: { position } });
}
