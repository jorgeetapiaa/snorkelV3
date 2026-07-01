const asyncHandler = require('../utils/asyncHandler');
const inspectionService = require('../services/inspectionService');

const createInspection = asyncHandler(async (req, res) => {
  const inspection = await inspectionService.createInspection(req.body);
  res.status(201).json({ data: inspection });
});

const listInspections = asyncHandler(async (req, res) => {
  const filter = req.query.hiveId ? { hive: req.query.hiveId } : {};
  const inspections = await inspectionService.listInspections(filter);
  res.json({ data: inspections });
});

module.exports = { createInspection, listInspections };
