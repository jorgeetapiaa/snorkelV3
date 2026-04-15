"use strict";

/**
 * @param {number} row
 * @param {number} col
 * @param {number} size
 */
function inBounds(row, col, size) {
  return row >= 0 && row < size && col >= 0 && col < size;
}

module.exports = { inBounds };
