"use strict";

const FLEET_P1 = [
  { row: 0, col: 0, length: 5, orientation: "horizontal" },
  { row: 2, col: 0, length: 4, orientation: "horizontal" },
  { row: 4, col: 0, length: 3, orientation: "horizontal" },
  { row: 6, col: 0, length: 3, orientation: "horizontal" },
  { row: 8, col: 0, length: 2, orientation: "horizontal" },
];

const FLEET_P2 = [
  { row: 0, col: 6, length: 5, orientation: "vertical" },
  { row: 1, col: 8, length: 4, orientation: "vertical" },
  { row: 6, col: 6, length: 3, orientation: "vertical" },
  { row: 6, col: 8, length: 3, orientation: "vertical" },
  { row: 8, col: 1, length: 2, orientation: "horizontal" },
];

module.exports = { FLEET_P1, FLEET_P2 };
