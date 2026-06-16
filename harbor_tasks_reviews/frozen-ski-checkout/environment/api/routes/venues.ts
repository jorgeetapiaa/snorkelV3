import { Router } from 'express';
import { listVenues, getVenue, createVenue } from '../controllers/VenueController.js';

export const venueRouter = Router();
venueRouter.get('/', listVenues);
venueRouter.get('/:id', getVenue);
venueRouter.post('/', createVenue);
