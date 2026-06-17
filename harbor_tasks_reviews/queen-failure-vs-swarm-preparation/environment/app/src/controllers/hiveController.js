const asyncHandler = require('../utils/asyncHandler');
const hiveService = require('../services/hiveService');

const createHive = asyncHandler(async (req, res) => {
  const hive = await hiveService.createHive(req.body);
  res.status(201).json({ data: hive });
});

const listHives = asyncHandler(async (req, res) => {
  const filter = req.query.apiaryId ? { apiary: req.query.apiaryId } : {};
  const hives = await hiveService.listHives(filter);
  res.json({ data: hives });
});

module.exports = { createHive, listHives };
