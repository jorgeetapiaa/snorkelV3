export const CELL = Object.freeze({
  WATER: "WATER",
  GLACIER: "GLACIER",
  ROCK: "ROCK",
  HUB: "HUB"
});

export const DIRS = Object.freeze({
  N: { dx: 0, dy: -1, axis: "y", sign: -1 },
  E: { dx: 1, dy: 0, axis: "x", sign: 1 },
  S: { dx: 0, dy: 1, axis: "y", sign: 1 },
  W: { dx: -1, dy: 0, axis: "x", sign: -1 }
});

export const VISION_RADIUS = 5;
export const FLOAT_CAPACITY = 8;
export const MAX_SPEED = 3;
