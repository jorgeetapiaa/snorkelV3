const Joi = require('joi');
const { objectId } = require('./commonValidators');

const createInspectionSchema = Joi.object({
  hive: objectId.required(),
  inspectedAt: Joi.date().required(),
  colonyStrength: Joi.string().valid('collapsing', 'weak', 'medium', 'strong').required(),
  broodFrames: Joi.number().min(0).max(20).required(),
  broodPattern: Joi.string().valid('solid', 'patchy', 'spotty', 'none').required(),
  queenSeen: Joi.boolean().required(),
  queenCells: Joi.string().valid('none', 'swarm', 'supersedure', 'emergency').default('none'),
  foodStoresKg: Joi.number().min(0).required(),
  varroaMitesPer100Bees: Joi.number().min(0).required(),
  smallHiveBeetleCount: Joi.number().min(0).default(0),
  diseaseSigns: Joi.array().items(
    Joi.string().valid('chalkbrood', 'sacbrood', 'american-foulbrood-suspect', 'european-foulbrood-suspect', 'deformed-wing-virus')
  ).default([]),
  temperament: Joi.string().valid('calm', 'watchful', 'defensive', 'aggressive').default('calm'),
  notes: Joi.string().trim().allow('').max(1000)
});

module.exports = { createInspectionSchema };
