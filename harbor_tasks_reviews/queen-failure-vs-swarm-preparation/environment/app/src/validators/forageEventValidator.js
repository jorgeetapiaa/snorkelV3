const Joi = require('joi');
const { objectId } = require('./commonValidators');

const createForageEventSchema = Joi.object({
  apiary: objectId.required(),
  eventDate: Joi.date().required(),
  eventType: Joi.string().valid('nectar-flow', 'dearth', 'pesticide-spray-nearby', 'bloom-start', 'extreme-wind', 'rain-lock-in').required(),
  severity: Joi.string().valid('low', 'medium', 'high').default('medium'),
  distanceKm: Joi.number().min(0),
  notes: Joi.string().trim().allow('').max(1000)
});

module.exports = { createForageEventSchema };
