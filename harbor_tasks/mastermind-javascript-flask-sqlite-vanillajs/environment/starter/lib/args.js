"use strict";

const minimist = require("minimist");

function parseCli(argv) {
  return minimist(argv);
}

module.exports = { parseCli };
