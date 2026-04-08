"use strict";

/** Standard Battleship board edge length. */
const BOARD_SIZE = 10;

const WATER_SYMBOL = ".";
const HIT_SYMBOL = "X";
const MISS_SYMBOL = "O";
/** Distinct or same as hit depending on TUI styling needs. */
const SINK_SYMBOL = "X";

module.exports = {
  BOARD_SIZE,
  WATER_SYMBOL,
  HIT_SYMBOL,
  MISS_SYMBOL,
  SINK_SYMBOL,
};
