"use strict";

const { WATER_SYMBOL } = require("./constants");

/**
 * Map an API shot result string ("hit", "miss", "sink") to the display
 * character used in the 10x10 target grid.
 *
 * @param {string} result - One of "hit", "miss", or "sink".
 * @returns {string} The single-character symbol to render in the grid cell.
 */
function symbolForResult(result) {
  // TODO: return the correct symbol for each result type.
  // "hit"  -> HIT_SYMBOL
  // "miss" -> MISS_SYMBOL
  // "sink" -> SINK_SYMBOL
  // anything else -> WATER_SYMBOL
  return WATER_SYMBOL;
}

module.exports = { symbolForResult };
