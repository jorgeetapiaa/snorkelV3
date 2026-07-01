import { Router } from 'express';
import { listAuditEntries, getAuditEntry } from '../controllers/AuditController.js';

export const auditRouter = Router();
auditRouter.get('/', listAuditEntries);
auditRouter.get('/:id', getAuditEntry);
