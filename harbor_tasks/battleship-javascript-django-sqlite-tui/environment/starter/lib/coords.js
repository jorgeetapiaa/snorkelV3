"use strict";

/**
 * @param {number} row
 * @param {number} col
 * @param {number} boardSize
 */
function inBounds(row, col, boardSize) {
  return (
    row >= 0 &&
    row < boardSize &&
    col >= 0 &&
    col < boardSize
  );
}

module.exports = { inBounds };
