const Joi = require('joi');
const { objectId } = require('./commonValidators');

const createInterventionLogSchema = Joi.object({
  hive: objectId.required(),
  performedAt: Joi.date().required(),
  interventionType: Joi.string().valid('feed', 'mite-treatment', 'queen-check', 'disease-isolation', 'pollination-hold', 'equipment-repair').required(),
  outcome: Joi.string().valid('resolved', 'monitoring', 'unresolved').default('monitoring'),
  notes: Joi.string().trim().allow('').max(1000)
});

module.exports = { createInterventionLogSchema };
