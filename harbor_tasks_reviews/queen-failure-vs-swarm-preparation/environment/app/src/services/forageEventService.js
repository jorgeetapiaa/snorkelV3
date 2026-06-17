const ForageEvent = require('../models/ForageEvent');
const Apiary = require('../models/Apiary');
const ApiError = require('../utils/apiError');

async function createForageEvent(payload) {
  const apiary = await Apiary.findById(payload.apiary);
  if (!apiary) {
    throw new ApiError(404, 'Apiary not found');
  }
  return ForageEvent.create(payload);
}

async function listForageEvents(filter = {}) {
  return ForageEvent.find(filter).populate('apiary').sort({ eventDate: -1 });
}

module.exports = { createForageEvent, listForageEvents };
