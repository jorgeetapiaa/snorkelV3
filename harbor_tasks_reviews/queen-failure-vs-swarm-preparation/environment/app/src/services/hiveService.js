const Hive = require('../models/Hive');
const Apiary = require('../models/Apiary');
const ApiError = require('../utils/apiError');

async function createHive(payload) {
  const apiary = await Apiary.findById(payload.apiary);
  if (!apiary) {
    throw new ApiError(404, 'Apiary not found');
  }
  return Hive.create(payload);
}

async function listHives(filter = {}) {
  return Hive.find(filter).populate('apiary').sort({ tag: 1 });
}

module.exports = { createHive, listHives };
