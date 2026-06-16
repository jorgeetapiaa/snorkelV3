import type { Request, Response } from 'express';
import { CustomerRepository } from '../../repositories/CustomerRepository.js';
import type { CreateCustomerDto } from '../../types/dtos.js';

const repo = new CustomerRepository();

export async function getCustomer(req: Request, res: Response): Promise<void> {
  const customer = await repo.findById(req.params['id']!);
  res.status(200).json({ data: customer });
}

export async function createCustomer(req: Request, res: Response): Promise<void> {
  const dto = req.body as CreateCustomerDto;
  const customer = await repo.create({
    name: dto.name,
    email: dto.email,
    age: dto.age,
    address: { street: '', city: '', state: '', zip: '' },
    loyaltyTier: dto.loyaltyTier ?? 'standard',
    isMember: false,
    status: 'active',
  });
  res.status(201).json({ data: customer });
}
