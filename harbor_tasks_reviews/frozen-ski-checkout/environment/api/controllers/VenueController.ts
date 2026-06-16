import type { Request, Response } from 'express';

export async function listVenues(req: Request, res: Response): Promise<void> {
  const page = parseInt(req.query['page'] as string) || 1;
  const pageSize = parseInt(req.query['pageSize'] as string) || 20;
  res.status(200).json({ data: [], pagination: { page, pageSize, totalCount: 0 } });
}

export async function getVenue(req: Request, res: Response): Promise<void> {
  const { id } = req.params;
  res.status(200).json({ data: { id, name: '', address: {}, maxOccupancy: 0 } });
}

export async function createVenue(req: Request, res: Response): Promise<void> {
  const body = req.body;
  res.status(201).json({ data: { id: `V-${Date.now()}`, ...body } });
}
