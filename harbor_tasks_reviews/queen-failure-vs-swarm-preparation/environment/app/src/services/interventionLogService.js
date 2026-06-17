const InterventionLog = require('../models/InterventionLog');
const Hive = require('../models/Hive');
const ApiError = require('../utils/apiError');

async function createInterventionLog(payload) {
  const hive = await Hive.findById(payload.hive);
  if (!hive) {
    throw new ApiError(404, 'Hive not found');
  }
  return InterventionLog.create(payload);
}

async function listInterventionLogs(filter = {}) {
  return InterventionLog.find(filter).populate('hive').sort({ performedAt: -1 });
}

module.exports = { createInterventionLog, listInterventionLogs };
