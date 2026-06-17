const asyncHandler = require('../utils/asyncHandler');
const interventionLogService = require('../services/interventionLogService');

const createInterventionLog = asyncHandler(async (req, res) => {
  const log = await interventionLogService.createInterventionLog(req.body);
  res.status(201).json({ data: log });
});

const listInterventionLogs = asyncHandler(async (req, res) => {
  const filter = req.query.hiveId ? { hive: req.query.hiveId } : {};
  const logs = await interventionLogService.listInterventionLogs(filter);
  res.json({ data: logs });
});

module.exports = { createInterventionLog, listInterventionLogs };
