"use strict";

const { sendJson } = require("../json");
const counters = require("../counters");

function handler(_req, res) {
  sendJson(res, counters.snapshot(), 200);
}

module.exports = { handler };
