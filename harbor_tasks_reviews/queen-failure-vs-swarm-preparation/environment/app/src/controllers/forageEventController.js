const asyncHandler = require('../utils/asyncHandler');
const forageEventService = require('../services/forageEventService');

const createForageEvent = asyncHandler(async (req, res) => {
  const forageEvent = await forageEventService.createForageEvent(req.body);
  res.status(201).json({ data: forageEvent });
});

const listForageEvents = asyncHandler(async (req, res) => {
  const filter = req.query.apiaryId ? { apiary: req.query.apiaryId } : {};
  const forageEvents = await forageEventService.listForageEvents(filter);
  res.json({ data: forageEvents });
});

module.exports = { createForageEvent, listForageEvents };
