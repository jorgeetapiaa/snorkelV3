import { Router } from 'express';
import { getCustomer, createCustomer } from '../controllers/CustomerController.js';
import { asyncHandler } from '../../app.js';

export const customerRouter = Router();

customerRouter.get('/:id', asyncHandler(getCustomer));
customerRouter.post('/', asyncHandler(createCustomer));
