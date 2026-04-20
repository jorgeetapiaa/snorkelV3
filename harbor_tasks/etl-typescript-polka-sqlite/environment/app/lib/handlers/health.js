"use strict";

const { sendJson } = require("../json");

function handler(_req, res) {
  sendJson(res, { status: "ok" }, 200);
}

module.exports = { handler };
