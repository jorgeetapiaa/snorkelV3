"use strict";

const {
  HIT_SYMBOL,
  MISS_SYMBOL,
  SINK_SYMBOL,
} = require("./constants");

/**
 * Map an API shot result to a single grid character.
 * @param {string} result
 * @returns {string | null}
 */
function resultToSymbol(result) {
  switch (result) {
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
