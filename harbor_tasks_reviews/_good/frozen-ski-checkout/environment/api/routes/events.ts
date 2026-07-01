import { Router } from 'express';
import { getEvent, listUpcomingEvents, getVenue } from '../controllers/EventController.js';
import { asyncHandler } from '../../app.js';

export const eventRouter = Router();

eventRouter.get('/', asyncHandler(listUpcomingEvents));
eventRouter.get('/:id', asyncHandler(getEvent));

export const venueRouter = Router();
venueRouter.get('/:id', asyncHandler(getVenue));
