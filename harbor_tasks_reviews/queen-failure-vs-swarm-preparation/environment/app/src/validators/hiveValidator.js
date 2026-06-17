const Joi = require('joi');
const { objectId } = require('./commonValidators');

const createHiveSchema = Joi.object({
  apiary: objectId.required(),
  tag: Joi.string().trim().min(1).max(40).required(),
  hiveType: Joi.string().valid('langstroth', 'top-bar', 'warre', 'nucleus-box').default('langstroth'),
  installedAt: Joi.date(),
  queenYear: Joi.number().integer().min(2015).max(2100),
  useForPollination: Joi.boolean().default(false),
  status: Joi.string().valid('active', 'inactive', 'quarantined', 'lost').default('active'),
  notes: Joi.string().trim().allow('').max(500)
});

module.exports = { createHiveSchema };
