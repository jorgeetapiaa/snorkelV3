"use strict";

const BOARD_SIZE = 10;
const WATER_SYMBOL = ".";
const HIT_SYMBOL = "X";
const MISS_SYMBOL = "O";
const SINK_SYMBOL = "X";

const API_BASE_URL = process.env.API_BASE_URL || "http://127.0.0.1:5000";

module.exports = {
  BOARD_SIZE,
  WATER_SYMBOL,
  HIT_SYMBOL,
  MISS_SYMBOL,
  SINK_SYMBOL,
  API_BASE_URL,
};
