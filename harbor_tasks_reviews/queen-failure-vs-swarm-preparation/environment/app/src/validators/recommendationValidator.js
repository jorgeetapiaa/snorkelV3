const Joi = require('joi');
const { objectId } = require('./commonValidators');

const previewQuerySchema = Joi.object({
  apiaryId: objectId,
  includeInactive: Joi.boolean().default(false),
  recentDays: Joi.number().integer().min(1).max(45).default(10)
});

module.exports = { previewQuerySchema };
