const Joi = require('joi');

const treatmentThresholds = Joi.object({
  varroaMitesPer100Bees: Joi.number().min(0),
  minimumFoodStoresKg: Joi.number().min(0),
  minimumBroodFrames: Joi.number().min(0),
  beetleWatchCount: Joi.number().min(0)
});

const createApiarySchema = Joi.object({
  name: Joi.string().trim().min(2).max(120).required(),
  region: Joi.string().trim().min(2).max(120).required(),
  floralZone: Joi.string().valid('mustard-belt', 'orchard-belt', 'urban-garden', 'forest-edge', 'mixed-crop').required(),
  pesticideAlertRadiusKm: Joi.number().min(0).default(3),
  treatmentThresholds: treatmentThresholds.default({}),
  active: Joi.boolean().default(true)
});

module.exports = { createApiarySchema };
