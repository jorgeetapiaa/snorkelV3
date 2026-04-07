"use strict";

const { HIT_SYMBOL, MISS_SYMBOL, SINK_SYMBOL } = require("./constants");

/**
 * Map API shot result strings to grid characters.
 * @param {string} result
 * @returns {string|null}
 */
function resultToSymbol(result) {
  switch (String(result).toLowerCase()) {
    case "hit":
      return HIT_SYMBOL;
    case "miss":
      return MISS_SYMBOL;
    case "sink":
      return SINK_SYMBOL;
    default:
      return null;
  }
}

module.exports = { resultToSymbol };
