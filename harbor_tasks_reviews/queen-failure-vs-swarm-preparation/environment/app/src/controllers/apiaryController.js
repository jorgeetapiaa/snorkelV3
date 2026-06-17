const asyncHandler = require('../utils/asyncHandler');
const apiaryService = require('../services/apiaryService');

const createApiary = asyncHandler(async (req, res) => {
  const apiary = await apiaryService.createApiary(req.body);
  res.status(201).json({ data: apiary });
});

const listApiaries = asyncHandler(async (req, res) => {
  const apiaries = await apiaryService.listApiaries();
  res.json({ data: apiaries });
});

module.exports = { createApiary, listApiaries };
