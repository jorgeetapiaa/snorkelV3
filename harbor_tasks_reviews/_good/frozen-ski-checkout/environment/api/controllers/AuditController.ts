import type { Request, Response } from 'express';

export async function listAuditEntries(req: Request, res: Response): Promise<void> {
  const page = parseInt(req.query['page'] as string) || 1;
  const pageSize = parseInt(req.query['pageSize'] as string) || 20;
  const entityId = req.query['entityId'] as string | undefined;
  res.status(200).json({ data: [], pagination: { page, pageSize, totalCount: 0 }, filter: { entityId } });
}

export async function getAuditEntry(req: Request, res: Response): Promise<void> {
  const { id } = req.params;
  res.status(200).json({ data: { id, eventType: 'booking_created', timestamp: new Date().toISOString() } });
}
