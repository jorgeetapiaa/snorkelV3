const Apiary = require('../models/Apiary');

async function createApiary(payload) {
  return Apiary.create(payload);
}

async function listApiaries() {
  return Apiary.find().sort({ name: 1 });
}

module.exports = { createApiary, listApiaries };
