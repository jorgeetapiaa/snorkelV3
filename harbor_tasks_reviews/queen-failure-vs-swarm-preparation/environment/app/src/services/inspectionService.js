const Inspection = require('../models/Inspection');
const Hive = require('../models/Hive');
const ApiError = require('../utils/apiError');

async function createInspection(payload) {
  const hive = await Hive.findById(payload.hive);
  if (!hive) {
    throw new ApiError(404, 'Hive not found');
  }
  return Inspection.create(payload);
}

async function listInspections(filter = {}) {
  return Inspection.find(filter).populate('hive').sort({ inspectedAt: -1 });
}

module.exports = { createInspection, listInspections };
